"""WebsiteSpec -> WebsitePlan: the structured planning input.

Phase 3 produces a validated description of a website. This package turns that
description into a *plan* -- a page inventory with routes, navigation, components,
forms, design tokens and (only where the specification justifies them) database
resources -- without asking a language model anything and without touching the
existing natural-language planner.

The rule that shapes every decision here: a website page is not a database
resource. A documentation site with 40 pages has 40 pages and zero resources, and
saying otherwise would generate a CRUD app nobody asked for. Resources are derived
exclusively from ``spec["entities"]`` (the Phase 1 bridge derived from observable
data surfaces), and only when that bridge declares data operations.
"""

import hashlib
import re

from core.domain import NAME_RE, RESERVED_FIELD_NAMES, SCALAR_TYPES, plural_name, snake
from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED, BASIS_UNKNOWN
from site_spec import validate_spec

PLAN_VERSION = "1.0"
ADAPTER = "website_plan/1.0"

# Characters the existing project-name contract accepts.
PROJECT_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,59}")

# A reconstruction of an existing website never needs a documented backend
# capability it did not observe. These are the fields the plan promises about
# what is known and what is not.
UNOBSERVED_BEHAVIOURS = (
    "form submission: no form was submitted during inspection, so validation, error surfaces and any server-side effect are unknown",
    "control activation: clicks, toggles, menus and tabs were counted, never exercised",
    "client-side state: tabs, modals, accordions and client routing were not measured",
    "authentication: access-controlled areas were not inspected",
    "data mutation: no create, update or delete was performed, so write behaviour is unknown",
)


class PlanBuildError(ValueError):
    """The specification cannot produce a plan, or the input is not a specification."""

    def __init__(self, reason, detail=""):
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason}: {detail}" if detail else reason)


def _copy_fact(value, fallback_basis=BASIS_UNKNOWN, note=""):
    """Copy a Phase 3 fact unchanged; anything else becomes an explicit unknown."""
    if isinstance(value, dict) and "basis" in value and "value" in value:
        return dict(value)
    if isinstance(value, dict):
        return {"value": "", "basis": fallback_basis, "note": note or "the specification declared no value"}
    return {"value": "" if value is None else value, "basis": fallback_basis, "note": note or "the specification declared no value"}


def _plain(fact):
    if isinstance(fact, dict) and "value" in fact:
        return fact.get("value")
    return fact


def _route_of(target, origin=""):
    """A navigation target as a route, or ``""`` when it is not on this origin."""
    text = str(target or "")
    if text.startswith("/") and not text.startswith("//"):
        return text
    if origin and text.startswith(origin):
        route = text[len(origin):] or "/"
        return route if route.startswith("/") else ""
    return ""


def _is_external(target, origin=""):
    text = str(target or "")
    if not text.startswith(("http://", "https://")):
        return False
    return not origin or not text.startswith(origin)


def project_name(spec):
    """A deterministic, contract-valid project name from the site's own title.

    The existing planner contract accepts ``[A-Za-z0-9][A-Za-z0-9 _-]{0,79}``, so
    characters such as ``.`` are replaced rather than dropped: "Welcome to
    Python.org" becomes "Welcome to Python org", which is still recognisably the
    site's name. Nothing is invented when the title is unknown -- the host is used
    and the plan says the title was unknown.
    """
    title = _plain((spec.get("identity") or {}).get("title")) or ""
    source = spec.get("source") or {}
    candidates = []
    for value in (title, source.get("origin", "").replace("https://", "").replace("http://", "")):
        text = re.sub(r"[^A-Za-z0-9 _-]+", " ", str(value or "")).strip(" -_")
        text = re.sub(r"\s+", " ", text)[:60].strip()
        if text and text[0].isalnum() and PROJECT_NAME_RE.fullmatch(text):
            candidates.append(text)
    return candidates[0] if candidates else "Reconstructed Website"


def _resource_from_entity(entity, pages_by_id, declared_routes):
    """Map one spec entity into a domain resource, or a reason why it is not one.

    Returns ``(resource, evidence, unmapped_fields, mapped_field_names)``.
    ``resource`` is ``None`` when the entity has no evidence-backed field, because a
    resource without fields is not a resource the existing contract would accept
    (``validate_resources``).
    """
    name = snake(entity.get("name", ""))
    if not NAME_RE.match(name):
        return None, {"rejected": f"entity name '{entity.get('name')}' is not a snake_case resource name"}, [], []
    fields, unmapped = [], []
    for field in entity.get("fields") or []:
        if not isinstance(field, dict):
            unmapped.append({"name": str(field), "reason": "field is not an object"})
            continue
        field_name = snake(field.get("name", ""))
        field_type = str(field.get("type", "")).strip().lower()
        basis = field.get("basis", BASIS_UNKNOWN)
        if not NAME_RE.match(field_name) or field_name in RESERVED_FIELD_NAMES:
            unmapped.append({"name": field.get("name", ""), "reason": "name is not a usable field name"})
            continue
        if field_type not in SCALAR_TYPES:
            # Guessing a type would invent a column; the field is dropped and the
            # reason is recorded so a reader can see what the specification said.
            unmapped.append(
                {
                    "name": field_name,
                    "reason": f"type '{field_type or '<empty>'}' is not one of the supported field types",
                    "declared_type": field_type,
                }
            )
            continue
        if basis not in (BASIS_OBSERVED, BASIS_INFERRED):
            unmapped.append({"name": field_name, "reason": "the field is not an observation or an inference"})
            continue
        fields.append({"name": field_name, "type": field_type, "required": bool(field.get("required"))})
    mapped = [field["name"] for field in fields]
    if not fields:
        return None, {"rejected": "no evidence-backed field could be mapped to a supported type"}, unmapped, mapped
    resource = {
        "name": name,
        "api_path": plural_name(name),
        "page": "",
        "components": [],
        "fields": fields,
    }
    surfaces = [str(item) for item in entity.get("evidence_surfaces") or []]
    evidence = {
        "basis": entity.get("basis", BASIS_INFERRED),
        "confidence": entity.get("confidence"),
        "evidence_surfaces": surfaces,
        "crud": dict(entity.get("crud_evidence") or {}),
        "source_pages": [
            page_id for page_id in entity.get("page_ids") or [] if page_id in pages_by_id
        ],
        "route_collisions": sorted(
            route for route in declared_routes if route.strip("/") == name
        ),
    }
    return resource, evidence, unmapped, mapped


def _write_evidence(evidence):
    """Whether a data surface declares a *write* operation.

    A table on a page proves the site displays data; it does not prove the site
    stores it. Only create/update/delete affordances justify a database resource,
    because only they require something to write to. A read-only listing is page
    content, and a reconstruction can render it as such.
    """
    crud = evidence.get("crud") or {}
    return any(bool(crud.get(key)) for key in ("create", "edit", "delete"))


def _navigation(items, pages_by_id, origin):
    """Navigation items with routes, page ids, and an explicit unresolved list."""
    resolved, unresolved, external = [], [], []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        target = str(item.get("target", ""))
        route = _route_of(target, origin)
        page_id = item.get("target_page_id") or ""
        entry = {
            "label": item.get("label", ""),
            "target": target,
            "route": route,
            "page_id": page_id if page_id in pages_by_id else "",
            "resolved": bool(item.get("resolved")) and page_id in pages_by_id,
            "basis": item.get("basis", BASIS_OBSERVED),
            "evidence": [dict(ref) for ref in item.get("evidence") or [] if isinstance(ref, dict)],
        }
        if entry["resolved"]:
            resolved.append(entry)
        elif route:
            # On our origin, so it should have been inspected: the plan says why
            # it is a destination it cannot describe rather than dropping it.
            entry["reason"] = "the route was never inspected, so its content and behaviour are unknown"
            unresolved.append(entry)
        elif _is_external(target, origin):
            external.append(entry)
        else:
            # An in-page anchor or an unusable target: still a real control, but
            # not a destination. Recording it keeps the plan honest about links
            # that go somewhere we cannot name.
            entry["reason"] = "target is not a page route on this origin"
            unresolved.append(entry)
    return {
        "items": resolved + unresolved,
        "resolved": resolved,
        "unresolved": unresolved,
        "external": external,
    }


def _page_entry(page):
    page_assets = page.get("assets") or {}
    return {
        "id": page.get("id", ""),
        "route": page.get("route", ""),
        "url": page.get("url", ""),
        "title": _copy_fact(page.get("title"), note="the page has no observed title"),
        "purpose": _copy_fact(page.get("purpose"), note="the specification recorded no page purpose"),
        "parent_id": page.get("parent_id") or "",
        "depth": int(page.get("depth") or 0),
        "layout": _copy_fact(page.get("layout"), note="the specification recorded no layout"),
        "sections": [
            {
                "order": int(section.get("order", section.get("index", 0)) or 0),
                "role": _copy_fact(section.get("role"), note="the section role was not classified"),
                "heading": section.get("heading", ""),
                "component_id": section.get("component_id", ""),
                "text_length": int(section.get("text_length") or 0),
                "link_count": int(section.get("link_count") or 0),
            }
            for section in page.get("sections") or []
        ],
        "components": list(page.get("components") or []),
        "forms": [
            {
                "id": form.get("id", ""),
                "method": str(form.get("method") or "GET").upper(),
                "action": form.get("action", ""),
                "control_count": int(form.get("control_count") or 0),
                "required_count": int(form.get("required_count") or 0),
                "submit_label": form.get("submit_label", ""),
                "controls": [
                    {
                        "tag": control.get("tag", ""),
                        "type": control.get("type", ""),
                        "name": control.get("name", ""),
                        "label": control.get("label", ""),
                        "required": bool(control.get("required")),
                        "disabled": bool(control.get("disabled")),
                        **({"options": [option.get("value", "") for option in control.get("options") or []]} if control.get("options") else {}),
                    }
                    for control in form.get("controls") or []
                ],
                # The distinction this plan must never lose: a form was observed,
                # its submission was not.
                "submission": {
                    "value": "unobserved",
                    "basis": BASIS_UNKNOWN,
                    "note": "the form was described from the DOM; it was never submitted",
                },
            }
            for form in page.get("forms") or []
        ],
        "collections": [
            {
                "kind": collection.get("kind", ""),
                "columns": [str(column) for column in collection.get("columns") or []],
                "row_count": int(collection.get("row_count") or collection.get("item_count") or 0),
                "in_nav": bool(collection.get("in_nav")),
            }
            for collection in page.get("collections") or []
        ],
        "assets": {
            "images": list(page_assets.get("images") or []),
            "stylesheets": list(page_assets.get("stylesheets") or []),
            "icons": list(page_assets.get("icons") or []),
        },
        "interactions": {
            "observed_counts": dict((page.get("interactions") or {}).get("counts") or {}),
            "candidates": [dict(candidate) for candidate in (page.get("interactions") or {}).get("candidates") or []],
        },
        "responsive": list(page.get("responsive") or []),
        "screenshot": page.get("screenshot", ""),
    }


def adapt(spec):
    """Turn a validated WebsiteSpec into a WebsitePlan.

    The specification must pass Phase 3's validator first: adapting an invalid
    spec would carry fabricated evidence into a plan that claims to be verified.
    """
    if not isinstance(spec, dict):
        raise PlanBuildError("invalid_input", "the specification must be a JSON object")
    report = validate_spec(spec)
    if not report.ok:
        first = report.errors[0]
        raise PlanBuildError(
            "invalid_spec",
            f"the specification does not validate ({first.code} at {first.path}: {first.message})",
        )

    source = spec.get("source") or {}
    origin = str(source.get("origin") or "")
    identity = spec.get("identity") or {}
    architecture = spec.get("information_architecture") or {}
    pages_in = [page for page in spec.get("pages") or [] if isinstance(page, dict)]
    if not pages_in:
        raise PlanBuildError("no_pages", "the specification declares no pages")

    pages_by_id = {str(page.get("id")): page for page in pages_in}
    declared_routes = {str(page.get("route") or ""): str(page.get("id") or "") for page in pages_in}

    pages = sorted((_page_entry(page) for page in pages_in), key=lambda item: item["id"])
    routes = sorted(
        (
            {
                "path": entry["route"],
                "page_id": entry["id"],
                "url": entry["url"],
                "basis": BASIS_OBSERVED,
                "evidence": [{"kind": "page", "ref": entry["url"], "page": entry["url"]}],
            }
            for entry in pages
        ),
        key=lambda item: item["path"],
    )

    # --- resources: only what the specification justifies -----------------
    resources, resource_evidence, unmapped = [], {}, {}
    for entity in spec.get("entities") or []:
        resource, evidence, unmapped_fields, mapped_fields = _resource_from_entity(entity, pages_by_id, declared_routes)
        name = snake(entity.get("name", ""))
        if resource is None:
            unmapped[name] = {
                "reason": evidence.get("rejected", ""),
                "fields": unmapped_fields,
                "mapped_fields": mapped_fields,
            }
            continue
        if not _write_evidence(evidence):
            # A list surface is content, not a database: mapping it to a CRUD
            # resource would generate an app the site never had. The fields are
            # still projected and reported, so a reader can see what the entity
            # supported and why it stopped here.
            unmapped[name] = {
                "reason": (
                    "the entity declares no create/update/delete evidence, so it is treated as page "
                    "content; an inferred entity stops at field evidence (rung 1) and a recorded "
                    "authoring form is a write affordance (rung 2), never an operation"
                ),
                "fields": unmapped_fields,
                "mapped_fields": mapped_fields,
                "evidence_surfaces": evidence.get("evidence_surfaces", []),
                "evidence_level": "field_evidence",
                "write_affordance": dict(entity.get("write_affordance") or {}),
                "basis": entity.get("basis", BASIS_INFERRED),
                "confidence": entity.get("confidence"),
                "source_pages": list(evidence.get("source_pages") or []),
            }
            continue
        resources.append(resource)
        resource_evidence[name] = {**evidence, "fields_without_evidence": []}
        if unmapped_fields:
            resource_evidence[name]["unmapped_fields"] = unmapped_fields
    resources.sort(key=lambda item: item["name"])

    if resources:
        project_type = "full_stack"
        type_basis = {
            "value": project_type,
            "basis": BASIS_INFERRED,
            "confidence": 0.6,
            "note": (
                f"{len(resources)} data surface(s) declare write operations, so the reconstruction needs a backend; "
                "no backend behaviour beyond those operations is planned"
            ),
        }
    else:
        project_type = "frontend_only"
        type_basis = {
            "value": project_type,
            "basis": BASIS_INFERRED,
            "confidence": 0.7,
            "note": "no data surface with write evidence was observed, so no backend is planned",
        }

    primary = _navigation(architecture.get("primary_nav"), pages_by_id, origin)
    footer = _navigation(architecture.get("footer_nav"), pages_by_id, origin)
    parents = {
        str(child): str(parent)
        for child, parent in (architecture.get("page_parents") or {}).items()
        if str(child) in pages_by_id
    }

    capabilities = {
        "multi_page": len(pages) > 1,
        "page_count": len(pages),
        "resource_count": len(resources),
        "requires_page_router": len(pages) > 1,
        "requires_data_backend": bool(resources),
        # What the *current* generation pipeline can render. Stated here, not
        # discovered later by a failing build: the F20 shell draws one tab per
        # domain resource, so a plan with no resources has nothing to render and a
        # plan with pages that have no resource loses its declared routes.
        "current_shell_support": {
            "supported": bool(resources),
            "basis": BASIS_INFERRED,
            "confidence": 0.5,
            "reason": (
                "the F20 shell renders one tab per domain resource; this plan declares resources to render"
                if resources
                else "the F20 shell renders one tab per domain resource and cannot render a plan with none"
            ),
            "limitation": "tabs are resources, not routes: declared routes are not rendered by the current shell",
        },
    }

    unknowns = []
    for gap in spec.get("gaps") or []:
        if not isinstance(gap, dict):
            continue
        unknowns.append(
            {
                "scope": gap.get("scope", ""),
                "reason": gap.get("reason", "unknown"),
                "detail": gap.get("detail", ""),
                "impact": gap.get("impact", "not inspected"),
            }
        )
    for item in (spec.get("interactions") or {}).get("unobserved") or []:
        unknowns.append(
            {"scope": "interaction", "reason": "unobserved", "detail": str(item), "impact": "not measurable from the inspection"}
        )

    plan = {
        "plan_version": PLAN_VERSION,
        "adapter": ADAPTER,
        "source": {
            "spec_version": spec.get("spec_version", ""),
            "reconstruction_id": spec.get("reconstruction_id", ""),
            "url": source.get("url", ""),
            "final_url": source.get("final_url", ""),
            "origin": origin,
            "authorized_by": source.get("authorized_by", ""),
            "inspection_artifacts": list(source.get("inspection_artifacts") or []),
            "spec_provenance": dict(spec.get("provenance_summary") or {}),
            "plan_id": _plan_id(spec),
        },
        "project": {
            "name": project_name(spec),
            "project_type": project_type,
            "type_basis": type_basis,
            "title": _copy_fact(identity.get("title"), note="the site declares no observed title"),
            "purpose": _copy_fact(identity.get("purpose"), note="no site purpose was recorded"),
            "language": _copy_fact(identity.get("language"), note="the site declares no language"),
            "audience": _copy_fact(identity.get("audience"), note="audience inference belongs to a later phase"),
            "scope": {
                "pages": len(pages),
                "resources": len(resources),
                "forms": sum(len(entry["forms"]) for entry in pages),
                "components": len(spec.get("components") or []),
                "has_backend_evidence": bool(resources),
            },
        },
        "pages": pages,
        "routes": routes,
        "navigation": {
            "primary": primary["items"],
            "footer": footer["items"],
            # Every destination the plan cannot name is listed here, so a validator
            # (and a reader) never has to guess whether a link was resolved.
            "unresolved": [{**item, "menu": "primary"} for item in primary["unresolved"]]
            + [{**item, "menu": "footer"} for item in footer["unresolved"]],
            "external": [{**item, "menu": "primary"} for item in primary["external"]]
            + [{**item, "menu": "footer"} for item in footer["external"]],
            "parents": dict(sorted(parents.items())),
            "route_tree": architecture.get("route_tree") or {},
        },
        "components": [
            {
                "id": component.get("id", ""),
                "kind": component.get("kind", ""),
                "page_ids": [page_id for page_id in component.get("appears_on") or [] if page_id in pages_by_id],
                "labels": list(component.get("labels") or []),
                "link_count": int(component.get("link_count") or 0),
                "grouping": _copy_fact(component.get("grouping"), note="the specification recorded no grouping"),
                "evidence": [dict(ref) for ref in component.get("evidence") or [] if isinstance(ref, dict)],
            }
            for component in sorted(spec.get("components") or [], key=lambda item: str(item.get("id")))
            if isinstance(component, dict)
        ],
        "design": {"tokens": _design_tokens(spec.get("design") or {})},
        "assets": _assets(spec.get("assets") or {}, pages_by_id),
        "resources": resources,
        "resource_evidence": dict(sorted(resource_evidence.items())),
        "unmapped_entities": dict(sorted(unmapped.items())),
        "unknowns": unknowns,
        "unobserved_behaviour": list(UNOBSERVED_BEHAVIOURS),
        "capabilities": capabilities,
        "provenance_summary": dict(spec.get("provenance_summary") or {}),
    }
    return plan


def _design_tokens(design):
    tokens = {}
    for key in ("palette_roles", "palette_raw", "shared_colours", "page_specific_colours", "type_scale", "font_stacks", "radii", "breakpoints", "dark_mode"):
        if key in design:
            tokens[key] = design[key]
    return tokens


def _assets(assets, pages_by_id):
    def keep(entries):
        kept = []
        for entry in entries or []:
            if not isinstance(entry, dict):
                continue
            sources = [page_id for page_id in entry.get("source_pages") or [] if page_id in pages_by_id]
            kept.append(
                {
                    "url": entry.get("url", ""),
                    "alt": entry.get("alt", ""),
                    "source_pages": sources,
                    "evidence": [dict(ref) for ref in entry.get("evidence") or [] if isinstance(ref, dict)],
                }
            )
        return sorted(kept, key=lambda item: item["url"])

    return {
        "images": keep(assets.get("images")),
        "stylesheets": keep(assets.get("stylesheets")),
        "icons": keep(assets.get("icons")),
        "fonts": keep(assets.get("fonts")),
        "font_families": list(assets.get("font_families") or []),
        "note": assets.get("note", ""),
    }


def _plan_id(spec):
    digest = hashlib.sha256()
    digest.update(str((spec.get("source") or {}).get("origin", "")).encode("utf-8"))
    digest.update(str(spec.get("reconstruction_id", "")).encode("utf-8"))
    for page in sorted(str(page.get("id", "")) for page in spec.get("pages") or [] if isinstance(page, dict)):
        digest.update(page.encode("utf-8"))
    return "wplan-" + digest.hexdigest()[:12]
