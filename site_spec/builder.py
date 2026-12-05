"""Build a WebsiteSpec from a Phase 2 inspection result.

Deterministic by construction: no timestamps are generated (the inspection's own
timestamps are copied), every collection is sorted by a stable key, and page
identifiers come from routes rather than crawl order. Building twice from the same
inspection therefore produces byte-identical JSON, which is a test.

Evidence is never regenerated from a summary: Phase 2 ``Fact`` objects (page
titles, section roles, palette measurements) are **copied verbatim**, so every
citation still points at the DOM selector, page and computed style that produced
it. New facts are only created where Phase 3 derives something (a page purpose, a
site purpose, a layout order) and they are always ``inferred`` with a confidence
and a note naming the structural signal.
"""

import hashlib

from site_inspection.model import (
    BASIS_INFERRED,
    BASIS_OBSERVED,
    BASIS_UNKNOWN,
    evidence,
    fact,
    walk_facts,
)
from site_inspection.urls import UrlRejected, canonicalize

from site_spec import analysis, inference
from site_spec.normalize import color_key, normalize_label, page_ids, path_of, route_key

SPEC_VERSION = "1.0"
BUILDER = "site_spec/1.0"

# Page purposes are structural categories, not semantics. Phase 4's analyst is
# what turns these into meaning; until then the vocabulary stays deliberately flat
# so nothing here can be mistaken for understanding.
PURPOSE_RULES = (
    ("form", "a form with three or more controls"),
    ("listing", "a table of three or more rows"),
    ("listing", "a list of five or more linked items"),
    ("navigation_hub", "twenty or more navigation links and little body text"),
    ("content", "long body text"),
)

SKIP_IMPACT = {
    "robots": "not inspected: robots.txt disallows it for our user agent",
    "depth": "not inspected: beyond the configured crawl depth",
    "page_limit": "not inspected: the page budget was reached",
    "binary": "not a page: linked file rather than a document",
    "cross_origin": "outside the inspected origin; recorded but never fetched",
    "nofollow": "not followed: the anchor declares rel=nofollow",
    "access_controlled": "not inspected: access is controlled",
    "blocked": "not inspected: refused by the address policy",
}


class SpecBuildError(ValueError):
    """The inspection input cannot produce a specification."""

    def __init__(self, reason, detail=""):
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason}: {detail}" if detail else reason)


def _ev_page(url, excerpt=""):
    return evidence("page", url or "about:blank", page=url, excerpt=excerpt)


def _copy_fact(source, key, url, fallback_note=""):
    """Copy a Phase 2 fact, keeping its value, basis, confidence and evidence."""
    value = (source or {}).get(key)
    if isinstance(value, dict) and "basis" in value and "value" in value:
        return value
    return fact("", BASIS_UNKNOWN, note=fallback_note or f"the inspection recorded no {key}")


def _infer_page_purpose(page):
    """Structural purpose category with the signal that produced it."""
    forms = page.get("forms") or []
    tables = page.get("tables") or []
    lists = page.get("lists") or []
    sections = page.get("structure", {}).get("sections") or []
    nav_links = sum(len(region.get("links") or []) for region in page.get("structure", {}).get("nav_regions") or [])
    text_length = sum(int(section.get("text_length") or 0) for section in sections)
    url = page.get("url", "")

    for name, note in PURPOSE_RULES:
        if name == "form":
            match = next((form for form in forms if int(form.get("control_count") or 0) >= 3), None)
            if match:
                return fact(
                    name,
                    BASIS_INFERRED,
                    confidence=0.5,
                    evidence=[evidence("form", match.get("css", ""), page=url, excerpt=match.get("action", ""))],
                    note=note,
                )
        elif name == "listing" and note.endswith("rows"):
            match = next((table for table in tables if int(table.get("row_count") or 0) >= 3), None)
            if match:
                return fact(
                    name,
                    BASIS_INFERRED,
                    confidence=0.5,
                    evidence=[evidence("selector", match.get("css", ""), page=url)],
                    note=note,
                )
        elif name == "listing":
            match = next(
                (
                    item
                    for item in lists
                    if int(item.get("item_count") or 0) >= 5
                    and item.get("has_links")
                    and not item.get("in_nav")
                ),
                None,
            )
            if match:
                return fact(
                    name,
                    BASIS_INFERRED,
                    confidence=0.45,
                    evidence=[evidence("selector", match.get("css", ""), page=url)],
                    note=note,
                )
        elif name == "navigation_hub":
            if nav_links >= 20 and text_length < 1500:
                return fact(
                    name,
                    BASIS_INFERRED,
                    confidence=0.4,
                    evidence=[_ev_page(url, f"{nav_links} navigation links")],
                    note=note,
                )
        elif name == "content":
            if text_length >= 1500:
                return fact(
                    name,
                    BASIS_INFERRED,
                    confidence=0.45,
                    evidence=[_ev_page(url, f"{text_length} characters of section text")],
                    note=note,
                )
    return fact("unknown", BASIS_UNKNOWN, note="no structural signal in this inspection")


def _infer_site_purpose(pages):
    categories = {}
    for page in pages:
        purpose = page.get("purpose") or {}
        value = purpose.get("value") if isinstance(purpose, dict) else ""
        if value and value != "unknown":
            categories[value] = categories.get(value, 0) + 1
    if not categories:
        return fact("unknown", BASIS_UNKNOWN, note="no page in this inspection had a structural purpose signal")
    ordered = sorted(categories.items(), key=lambda item: (-item[1], item[0]))
    leader, count = ordered[0]
    label = {
        "content": "content_site",
        "navigation_hub": "navigation_site",
        "listing": "listing_site",
        "form": "form_site",
    }.get(leader, "mixed_site")
    if len(ordered) > 1 and ordered[1][1] == count:
        label = "mixed_site"
    return fact(
        label,
        BASIS_INFERRED,
        confidence=0.4,
        evidence=[evidence("page", page.get("url", ""), page=page.get("url", "")) for page in pages[:3]],
        note=f"{count} of {len(pages)} pages classified as {leader} by structural signals",
    )


def _layout_fact(page):
    sections = page.get("structure", {}).get("sections") or []
    roles = []
    for section in sections:
        role = (section.get("role") or {}).get("value") or section.get("tag") or "section"
        roles.append(str(role))
    if not roles:
        return fact("unknown", BASIS_UNKNOWN, note="no sections were extracted")
    url = page.get("url", "")
    value = " -> ".join(roles)
    refs = [evidence("selector", section.get("css", ""), page=url) for section in sections[:4] if section.get("css")]
    return fact(
        value,
        BASIS_INFERRED,
        confidence=0.55,
        evidence=refs or [_ev_page(url)],
        note="section order with role labels; roles are class/tag heuristics",
    )


def _sections(page, component_of_section):
    url = page.get("url", "")
    result = []
    for section in page.get("structure", {}).get("sections") or []:
        css = section.get("css", "")
        result.append(
            {
                "index": section.get("index", 0),
                "tag": section.get("tag", ""),
                "css": css,
                "heading": section.get("heading", ""),
                "text_length": section.get("text_length", 0),
                "link_count": section.get("link_count", 0),
                "child_kinds": list(section.get("child_kinds") or []),
                "has_form": section.get("has_form", False),
                "has_table": section.get("has_table", False),
                "has_image": section.get("has_image", False),
                # Copied verbatim: an inferred role stays inferred, with its evidence.
                "role": section.get("role") or fact("unknown", BASIS_UNKNOWN, note="the inspection did not classify this section"),
                "component_id": component_of_section.get((url, section.get("index")), ""),
                "evidence": [evidence("selector", css, page=url)] if css else [],
            }
        )
    return result


def _forms(page):
    url = page.get("url", "")
    forms = []
    for form in page.get("forms") or []:
        controls = []
        for control in form.get("controls") or []:
            entry = {
                "tag": control.get("tag", ""),
                "type": control.get("type", ""),
                "name": control.get("name", ""),
                "label": control.get("label", ""),
                "required": bool(control.get("required")),
                "disabled": bool(control.get("disabled")),
                "placeholder": control.get("placeholder", ""),
                "css": control.get("css", ""),
            }
            if control.get("options") is not None:
                entry["options"] = [
                    {"value": option.get("value", ""), "label": option.get("label", ""), "selected": bool(option.get("selected"))}
                    for option in control.get("options") or []
                ]
            if control.get("rows"):
                entry["rows"] = control.get("rows")
            if control.get("cols"):
                entry["cols"] = control.get("cols")
            if control.get("button_label"):
                entry["button_label"] = control.get("button_label")
            controls.append(entry)
        form_id = f"form-{route_key(url).strip('/').replace('/', '-') or 'root'}-{form.get('index', 0)}"
        forms.append(
            {
                "id": form_id,
                "page_id": "",
                "method": form.get("method", "GET"),
                "action": form.get("action", ""),
                "enctype": form.get("enctype", ""),
                "control_count": form.get("control_count", len(controls)),
                "required_count": form.get("required_count", 0),
                "submit_label": form.get("submit_label", ""),
                "controls": controls,
                "evidence": [evidence("form", form.get("css", ""), page=url, excerpt=form.get("action", ""))],
            }
        )
    return forms


def _collections(page):
    collections = []
    for table in page.get("tables") or []:
        collections.append(
            {
                "kind": "table",
                "css": table.get("css", ""),
                "columns": list(table.get("columns") or []),
                "row_count": table.get("row_count", 0),
                "sample_row": list(table.get("sample_row") or []),
            }
        )
    for item in page.get("lists") or []:
        collections.append(
            {
                "kind": f"list:{item.get('kind', 'ul')}",
                "css": item.get("css", ""),
                "item_count": item.get("item_count", 0),
                "item_shape": list(item.get("item_shape") or []),
                "in_nav": bool(item.get("in_nav")),
            }
        )
    return collections


def _interaction_unobserved():
    """What this specification explicitly does not know about behaviour."""
    return [
        "no control was activated: clicks, toggles and menus are counted, never exercised",
        "no form was submitted, so validation behaviour and error surfaces are unobserved",
        "client-side state transitions (tabs, modals, accordions) are unobserved",
        "hover, focus and disabled visual states were not measured",
        "sorting, filtering, search and pagination behaviour is unobserved",
        "authenticated and access-controlled areas were not inspected",
    ]


def _assets(pages, identifiers):
    images = {}
    stylesheets = {}
    icons = {}
    fonts = set()
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        if not page_id:
            continue
        url = page.get("url", "")
        for image in page.get("assets", {}).get("images") or []:
            src = (image.get("src") or "").strip()
            if not src:
                continue
            record = images.setdefault(
                src,
                {
                    "url": src,
                    "alt": image.get("alt", ""),
                    "alt_present": bool(image.get("alt_present")),
                    "natural": list(image.get("natural") or []),
                    "source_pages": set(),
                    "evidence": [],
                },
            )
            record["source_pages"].add(page_id)
            record["evidence"].append(evidence("asset", src, page=url))
        for href in page.get("assets", {}).get("stylesheets") or []:
            record = stylesheets.setdefault(
                href, {"url": href, "source_pages": set(), "evidence": []}
            )
            record["source_pages"].add(page_id)
            record["evidence"].append(evidence("asset", href, page=url))
        for icon in page.get("assets", {}).get("icons") or []:
            href = (icon.get("href") or "").strip()
            if not href:
                continue
            record = icons.setdefault(
                href, {"url": href, "rel": icon.get("rel", ""), "sizes": icon.get("sizes", ""), "source_pages": set()}
            )
            record["source_pages"].add(page_id)
        for family in page.get("assets", {}).get("font_faces") or []:
            fonts.add(str(family))

    def finish(records, with_evidence=True):
        ordered = []
        for key in sorted(records):
            record = records[key]
            record["source_pages"] = sorted(record["source_pages"])
            if with_evidence:
                record["evidence"] = record["evidence"][:3]
            ordered.append(record)
        return ordered

    return {
        "images": finish(images),
        "stylesheets": finish(stylesheets),
        "icons": finish(icons, with_evidence=False),
        # Phase 2 reads computed ``font-family`` values, never the @font-face URLs or
        # the font files behind them, so there is no font *asset* to declare. The
        # families themselves are measured and live in design.font_stacks.
        "fonts": [],
        "font_families": sorted(fonts),
        "mirrored": False,
        "note": (
            "references only: no asset was downloaded in Phase 2 or Phase 3; "
            "fonts lists font files (none were measured), font_families lists the "
            "font-family stacks observed in computed styles"
        ),
    }


def _gaps(inspection, identifiers, pages):
    gaps = []
    for error in inspection.get("errors") or []:
        gaps.append(
            {
                "scope": error.get("url") or "inspection",
                "reason": error.get("reason", "error"),
                "detail": error.get("detail", ""),
                "impact": f"inspection stage {error.get('stage', 'unknown')} failed",
            }
        )
    for page in inspection.get("pages") or []:
        if not page.get("error"):
            continue
        gaps.append(
            {
                "scope": page.get("url") or page.get("requested_url") or "",
                "reason": "page_failed",
                "detail": page["error"],
                "impact": "page discovered but not inspected; absent from the page inventory",
            }
        )
    for skip in inspection.get("skipped") or []:
        gaps.append(
            {
                "scope": skip.get("url", ""),
                "reason": skip.get("reason", "skipped"),
                "detail": skip.get("detail", ""),
                "impact": SKIP_IMPACT.get(skip.get("reason", ""), "not inspected"),
            }
        )
    for page in pages:
        page_id = identifiers.get(page.get("url", ""))
        for gap in page.get("unavailable") or []:
            gaps.append(
                {
                    "scope": f"{page_id}:{gap.get('field', '')}",
                    "reason": gap.get("reason", "unavailable"),
                    "detail": gap.get("detail", ""),
                    "impact": "the specification records this as missing rather than guessing it",
                }
            )
    return gaps


def _provenance(spec):
    observed = inferred = unknown = with_evidence = 0
    for _, item in walk_facts(spec):
        basis = item.get("basis")
        if basis == BASIS_OBSERVED:
            observed += 1
            if item.get("evidence"):
                with_evidence += 1
        elif basis == BASIS_INFERRED:
            inferred += 1
        else:
            unknown += 1
    total = observed + inferred + unknown
    return {
        "observed_fields": observed,
        "inferred_fields": inferred,
        "unknown_fields": unknown,
        "fields_with_evidence": with_evidence,
        "evidence_ratio": round(with_evidence / observed, 3) if observed else 0.0,
        "inferred_ratio": round(inferred / total, 3) if total else 0.0,
    }


def _is_internal(target, origin):
    """A target is internal when it is a route or an absolute URL on our origin."""
    if target.startswith("/"):
        return True
    return bool(origin) and target.startswith(origin)


def _navigation_items(nav_entry, identifiers, page_urls, origin=""):
    """Navigation items with resolvable internal targets.

    ``analysis`` stores a same-origin link as its route and keeps a cross-origin
    link absolute, so resolution has to read both forms. An unresolved internal
    target is not an error here: the validator reports it unless the inspection
    recorded a gap for that destination.
    """
    items = []
    entry = nav_entry["group"] if nav_entry else None
    if entry is None:
        return items
    by_route = {route_key(url): identifiers[url] for url in page_urls if url in identifiers}
    for label, target in entry.key:
        if target == "#":
            # An in-page anchor ("Skip to content") is a control on the page, not a
            # destination. It stays in the component's labels and link_targets; it is
            # not an information-architecture entry.
            continue
        resolved = ""
        if _is_internal(target, origin):
            key = route_key(target)
            if not key.startswith("/"):
                key = route_key(origin + key)
            resolved = by_route.get(key, "")
            if not resolved and target.startswith("http"):
                try:
                    resolved = by_route.get(route_key(canonicalize(target)), "")
                except UrlRejected:
                    resolved = ""
        first_page_id = entry.page_ids[0] if entry.page_ids else ""
        items.append(
            {
                "label": label,
                "target": target,
                "target_page_id": resolved,
                "resolved": bool(resolved),
                "basis": BASIS_OBSERVED,
                "evidence": [
                    evidence(
                        "link",
                        target,
                        page=analysis._url_for_page_id(first_page_id, identifiers),
                        excerpt=label,
                    )
                ],
            }
        )
    items.sort(key=lambda item: (item["target"], item["label"]))
    return items


def build_spec(inspection, artifacts=()):
    """Convert a Phase 2 inspection dict into a validated-shape WebsiteSpec."""
    if not isinstance(inspection, dict):
        raise SpecBuildError("invalid_input", "the inspection must be a JSON object")
    for key in ("requested_url", "entry_url", "origin", "pages"):
        if key not in inspection:
            raise SpecBuildError("invalid_input", f"the inspection has no '{key}'")
    if not inspection.get("entry_url"):
        raise SpecBuildError(
            "no_landing_page",
            "the inspection never reached a landing document; there is nothing to specify",
        )
    if not isinstance(inspection["pages"], list):
        raise SpecBuildError("invalid_input", "'pages' must be a list")

    pages_in = [page for page in inspection["pages"] if isinstance(page, dict) and not page.get("error")]
    if not pages_in:
        raise SpecBuildError("no_pages", "the inspection produced no inspected pages")
    # Page order in the JSON is crawl completion order, which depends on concurrency
    # and timeouts. Sorting here is what makes "first observation wins" (asset alt
    # text, type samples) and every evidence list reproduce byte for byte.
    pages_in.sort(key=lambda page: str(page.get("url", "")))

    urls = [page.get("url", "") for page in pages_in if page.get("url")]
    identifiers = page_ids(urls)
    analysis_bundle = analysis.analyze(pages_in, identifiers)

    # Which component covers which section, decided from the analysis grouping.
    component_of_section = {}
    for component in analysis_bundle["components"]:
        if not component["id"].startswith("section-"):
            continue
        for page in pages_in:
            for section in page.get("structure", {}).get("sections") or []:
                signature_heading = normalize_label(section.get("heading", ""))
                if component["anatomy"]["heading"] == signature_heading and component["anatomy"]["tag"] == str(
                    section.get("tag") or ""
                ):
                    component_of_section[(page.get("url", ""), section.get("index"))] = component["id"]

    pages = []
    for page in sorted(pages_in, key=lambda item: item.get("url", "")):
        url = page.get("url", "")
        page_id = identifiers.get(url)
        if not page_id:
            continue
        forms = _forms(page)
        for form in forms:
            form["page_id"] = page_id
        pages.append(
            {
                "id": page_id,
                "route": path_of(url),
                "url": url,
                "status": page.get("status", 0),
                "depth": page.get("depth", 0),
                "discovered_on": page.get("discovered_on", ""),
                "parent_id": analysis_bundle["parents"].get(page_id),
                "content_type": page.get("content_type", ""),
                "title": _copy_fact(page.get("identity") or {}, "title", url, "the page has no title"),
                "language": _copy_fact(page.get("identity") or {}, "lang", url, "the page declares no language"),
                "meta_description": _copy_fact(
                    page.get("identity") or {}, "meta_description", url, "the page has no meta description"
                ),
                "canonical_url": _copy_fact(
                    page.get("identity") or {}, "canonical_url", url, "the page has no canonical link"
                ),
                "purpose": _infer_page_purpose(page),
                "layout": _layout_fact(page),
                "sections": _sections(page, component_of_section),
                "components": list(analysis_bundle["page_components"].get(page_id, [])),
                "collections": _collections(page),
                "forms": forms,
                "interactions": {
                    "counts": dict(page.get("interactions", {}).get("counts") or {}),
                    "candidates": list(page.get("interactions", {}).get("candidates") or []),
                },
                "assets": {
                    "images": [image.get("src", "") for image in page.get("assets", {}).get("images") or [] if image.get("src")],
                    "stylesheets": list(page.get("assets", {}).get("stylesheets") or []),
                    "icons": [icon.get("href", "") for icon in page.get("assets", {}).get("icons") or [] if icon.get("href")],
                },
                "responsive": list(page.get("responsive") or []),
                "coverage": {
                    "unavailable": list(page.get("unavailable") or []),
                    "console_errors": len(page.get("console_errors") or []),
                    "failed_requests": len(page.get("failed_requests") or []),
                    "body_bytes": page.get("body_bytes", 0),
                },
                "screenshot": page.get("screenshot", ""),
            }
        )

    # Primary / footer navigation from the shared nav groups.
    origin = str(inspection.get("origin") or "")
    primary_items = []
    footer_items = []
    if analysis_bundle["primary"]:
        _primary_component_id, primary_entry = analysis_bundle["primary"]
        primary_items = _navigation_items(primary_entry, identifiers, urls, origin)
    footer_group = next(
        (entry for entry in sorted(
            analysis_bundle["nav_groups"],
            key=lambda item: (-item["group"].coverage, -item["group"].link_count),
        ) if entry["group"].in_footer),
        None,
    )
    if footer_group:
        footer_items = _navigation_items(footer_group, identifiers, urls, origin)

    # Entity hypotheses come from the shared inference module, so the same
    # evidence produces the same entity here and in the semantic analyser. Only
    # supported hypotheses are published; a route family alone is not an entity.
    entities = inference.entities(pages, list(primary_items) + list(footer_items))

    design = {
        "palette_raw": analysis_bundle["palette"],
        "palette_roles": {
            "text_primary": _role_fact(analysis.color_role(pages_in, identifiers, "body", "color")),
            "surface": _role_fact(analysis.color_role(pages_in, identifiers, "body", "background_color")),
            "accent": _role_fact(analysis.color_role(pages_in, identifiers, "a", "color")),
        },
        "type_scale": analysis_bundle["type_scale"],
        "font_stacks": analysis_bundle["fonts"],
        "shared_colours": analysis_bundle["shared_colours"],
        "page_specific_colours": analysis_bundle["page_colours"],
        "radii": analysis_bundle["radii"],
        "breakpoints": _breakpoints_fact(analysis_bundle["media_queries"], pages_in),
        "dark_mode": fact(
            "",
            BASIS_UNKNOWN,
            note="color-scheme preference was not measured; Phase 2 reads rendered styles only",
        ),
    }

    interactions = {
        "forms": [form for page in pages for form in page["forms"]],
        "candidates": [
            {"page_id": page["id"], **candidate}
            for page in pages
            for candidate in page["interactions"].get("candidates") or []
        ],
        "counts": _sum_counts(pages),
        "links": {
            "total": sum(int(page.get("links", {}).get("total") or 0) for page in pages_in),
            "internal": sum(int(page.get("links", {}).get("internal") or 0) for page in pages_in),
            "external_hosts": sorted(
                {
                    host
                    for page in pages_in
                    for host in page.get("links", {}).get("external_hosts") or []
                }
            ),
        },
        "unobserved": _interaction_unobserved(),
        "note": "forms and controls are described from the DOM; nothing was submitted or activated",
    }

    identity = {
        "title": _site_title(pages, inspection),
        "purpose": _infer_site_purpose(pages),
        "audience": fact(
            "",
            BASIS_UNKNOWN,
            note="no semantic model in Phase 3; audience inference belongs to Phase 4's analyst",
        ),
        "language": _site_language(pages),
    }

    spec = {
        "spec_version": SPEC_VERSION,
        "builder": BUILDER,
        "reconstruction_id": _reconstruction_id(inspection, urls),
        "source": {
            "url": inspection.get("requested_url", ""),
            "final_url": inspection.get("entry_url", ""),
            "origin": inspection.get("origin", ""),
            "fetched_at": inspection.get("started_at", ""),
            "finished_at": inspection.get("finished_at", ""),
            "duration_seconds": inspection.get("duration_seconds", 0),
            "user_agent": (inspection.get("limits") or {}).get("user_agent", ""),
            "http_status": pages_in[0].get("status", 0) if pages_in else 0,
            "authorized_by": "user",
            "inspection_version": inspection.get("inspection_version", ""),
            "inspection_artifacts": [str(item) for item in artifacts],
        },
        "limits": {
            **{key: value for key, value in (inspection.get("limits") or {}).items() if key != "user_agent"},
            "pages_visited": len(pages_in),
            "limits_hit": list(inspection.get("limits_hit") or []),
            "pages_discovered": len(pages_in) + len(inspection.get("skipped") or []),
            "pages_skipped": len(inspection.get("skipped") or []),
            "pages_failed": len([page for page in inspection.get("pages") or [] if page.get("error")]),
        },
        "identity": identity,
        "pages": pages,
        "information_architecture": {
            "primary_nav": primary_items,
            "footer_nav": footer_items,
            "route_tree": analysis_bundle["route_tree"],
            "page_parents": {
                page_id: identifiers.get(parent) if parent else None
                for page_id, parent in sorted(analysis_bundle["parents"].items())
            },
        },
        "components": analysis_bundle["components"],
        "design": design,
        "assets": _assets(pages_in, identifiers),
        "interactions": interactions,
        "analysis": {
            "thresholds": analysis_bundle["thresholds"],
            "purpose_rules": [
                {"purpose": purpose, "signal": signal} for purpose, signal in PURPOSE_RULES
            ],
            "duplicate_groups": analysis_bundle["duplicates"],
            "conflicts": analysis_bundle["conflicts"],
            "shared_regions": [
                {
                    "kind": "footer-navigation" if entry["group"].in_footer else "navigation",
                    "page_ids": list(entry["group"].page_ids),
                    "link_count": entry["group"].link_count,
                    "grouping": "identical" if entry["exact"] else "similar",
                    "similarity": round(entry["similarity"], 3),
                }
                for entry in analysis_bundle["nav_groups"]
            ],
            "coverage": {
                "pages_inspected": len(pages_in),
                "pages_failed": len([page for page in inspection.get("pages") or [] if page.get("error")]),
                "pages_skipped": len(inspection.get("skipped") or []),
                "blocked_requests": len(inspection.get("blocked_requests") or []),
                "limits_hit": list(inspection.get("limits_hit") or []),
            },
        },
        "entities": entities,
        "entities_note": (
            "entities are evidence-backed hypotheses: two independent signal groups (a route family, "
            "a repeated listing, navigation naming the family) and, for field names, an authoring "
            "form that was recorded; no identity, ownership, permission or write operation is claimed"
        ),
        "gaps": _gaps(inspection, identifiers, pages_in),
    }
    spec["provenance_summary"] = _provenance(spec)
    return spec


# --------------------------------------------------------------------- helpers
def _role_fact(role):
    if not role:
        return fact("", BASIS_UNKNOWN, note="no computed-style sample for this role")
    return fact(role["value"], BASIS_OBSERVED, evidence=role["evidence"])


def _breakpoints_fact(queries, pages):
    if not queries:
        return fact("", BASIS_UNKNOWN, note="no same-origin stylesheet rules were readable")
    url = pages[0].get("url", "") if pages else ""
    return fact(
        list(queries),
        BASIS_OBSERVED,
        evidence=[
            evidence("computed-style", f"CSSMediaRule conditionText: {query}", page=url) for query in queries[:4]
        ],
        note="media conditions read from CSSOM; layout thresholds are not inferred from them",
    )


def _sum_counts(pages):
    totals = {}
    for page in pages:
        for key, value in (page["interactions"].get("counts") or {}).items():
            if isinstance(value, (int, float)):
                totals[key] = totals.get(key, 0) + int(value)
    return dict(sorted(totals.items()))


def _site_title(pages, inspection):
    """The site title comes from the landing page, not from the alphabetically first.

    ``pages`` is sorted by URL for reproducibility, so picking ``pages[0]`` would
    label a site by whichever page happens to sort first. The entry document is the
    one the user asked for, and it is the only page whose title describes the site.
    """
    if not pages:
        return fact("", BASIS_UNKNOWN, note="no inspected page")
    entry_url = str(inspection.get("entry_url") or "")
    landing = next((page for page in pages if entry_url and page.get("url") == entry_url), None)
    if landing is None:
        landing = sorted(pages, key=lambda page: (int(page.get("depth") or 0), str(page.get("url", ""))))[0]
    title = landing["title"]
    if title.get("basis") == BASIS_OBSERVED and title.get("value"):
        return title
    origin = inspection.get("origin", "")
    return fact(origin.replace("https://", "").replace("http://", ""), BASIS_UNKNOWN, note="no observed page title")


def _site_language(pages):
    for page in pages:
        language = page.get("language") or {}
        if language.get("basis") == BASIS_OBSERVED and language.get("value"):
            return language
    return fact("", BASIS_UNKNOWN, note="no inspected page declared a language")


def _reconstruction_id(inspection, urls):
    digest = hashlib.sha256()
    digest.update(str(inspection.get("origin", "")).encode("utf-8"))
    digest.update(str(inspection.get("started_at", "")).encode("utf-8"))
    for url in sorted(urls):
        digest.update(url.encode("utf-8"))
    return "rec-" + digest.hexdigest()[:12]


def spec_color_key(value):
    """Exposed for tests: the one spelling used for measured colours."""
    return color_key(value)
