"""Turn recorded evidence into entity hypotheses.

The rule this module implements, in one sentence: a candidate entity is supported
only when **two independent observations** agree about it, and it only ever gets
**field names** from an authoring form that was actually recorded.

That gives three deliberately narrow outcomes:

``supported``
    Two independent signal groups agree -- for example a route family and a
    repeated listing on it. The candidate may be named, and it carries the
    citations that produced it.
``unsupported``
    One group matched. A route prefix alone is a hint, so the candidate is
    returned with basis ``unknown`` and a confidence of ``0.0``; Phase 3 does not
    publish it as an entity, and the semantic analyser records it as a weak
    candidate.
``absent``
    Nothing matched, and there is no candidate at all.

What a *supported* candidate still does not claim: identity, uniqueness,
ownership, lifecycle, permissions, API routes or write operations. An authoring
form is recorded as a **write affordance** (evidence that the control exists) and
never as an operation. ``crud_evidence`` is emitted as all-false for exactly that
reason: nothing in this phase observed a request that stored anything, so nothing
here may say a write is possible.

Determinism: candidates are sorted by name, pages by identifier, fields in DOM
order within their form, and evidence in a fixed signal order. No clock, no random
identifier and no environment value is read.
"""

from site_spec.hypotheses import (
    authoring_forms,
    entity_name,
    field_candidates,
    form_reference,
    independent_groups,
    inferred_confidence,
    listing_pages,
    nav_matches,
    normalize_pages,
    route_families,
    route_family_routes,
)

# The signal identifiers and groups these hypotheses rest on. They are the
# semantic catalogue's own identifiers, kept here as strings so Phase 3 does not
# depend on Phase B1's package.
SIGNAL_FAMILY = "S_PRODUCT_DETAIL_FAMILY"
SIGNAL_LISTING = "S_UNIFORM_LISTING"
SIGNAL_ROUTES = "S_PRODUCT_ROUTE"

_WEIGHT_FAMILY = 3
_WEIGHT_LISTING = 3
_WEIGHT_ROUTES = 3


def _signal(signal_id, group, weight, ref_kind, ref, page, matched, excerpt=""):
    return {
        "signal": signal_id,
        "group": group,
        "weight": weight,
        "ref_kind": ref_kind,
        "ref": str(ref or "").strip() or "page",
        "page_id": str(page.get("id") or ""),
        "page_url": str(page.get("url") or ""),
        "matched": str(matched or "")[:80],
        "excerpt": str(excerpt or "")[:200],
    }


def _candidate(prefix, pages, listing_entries, navigation, page_urls):
    """One family's hypothesis, or ``None`` when the family has no usable name."""
    name = entity_name(prefix)
    if not name:
        return None

    signals = []
    for page in pages:
        signals.append(
            _signal(
                SIGNAL_FAMILY,
                "catalogue_family",
                _WEIGHT_FAMILY,
                "page",
                page.get("url") or page.get("route"),
                page,
                prefix,
                page.get("route") or "",
            )
        )
    for page, _collection, rows in listing_entries:
        signals.append(
            _signal(
                SIGNAL_LISTING,
                "listing_shape",
                _WEIGHT_LISTING,
                "page",
                page.get("url") or page.get("route"),
                page,
                f"{rows} items",
                page.get("route") or "",
            )
        )
    for item in navigation:
        page_id = str(item.get("page_id") or "")
        signals.append(
            _signal(
                SIGNAL_ROUTES,
                "catalogue_routes",
                _WEIGHT_ROUTES,
                "link",
                item.get("target") or item.get("route") or "",
                {"id": page_id, "url": page_urls.get(page_id, "")},
                prefix,
                item.get("label") or "",
            )
        )

    # Field evidence exists only where an authoring form was recorded on a page of
    # this family. Listing cards contribute nothing: a card shows what a record
    # looks like, not what a form may write.
    fields, unmapped, forms = [], [], []
    form_evidence = []
    for page, form in authoring_forms(pages):
        form_fields, form_unmapped = field_candidates(page, form)
        forms.append(
            {
                "id": str(form.get("id") or ""),
                "page_id": str(page.get("id") or ""),
                "page_url": str(page.get("url") or ""),
                "submit_label": str(form.get("submit_label") or ""),
                "action": str(form.get("action") or ""),
                "method": str(form.get("method") or "GET").upper(),
                "fields": [field["name"] for field in form_fields],
            }
        )
        for field in form_fields:
            if all(field["name"] != existing["name"] for existing in fields):
                fields.append(field)
        for entry in form_unmapped:
            if all(entry["name"] != existing["name"] for existing in unmapped):
                unmapped.append(entry)
        # The form is a write *affordance*, not a signal about the entity's
        # kind, so it annotates the affordance record and never promotes the
        # entity to OBSERVED on its own.
        summary = str(form.get("submit_label") or "").strip() or "an authoring control"
        form_evidence.append(
            {
                "kind": "form",
                "ref": form_reference(form),
                "page": str(page.get("url") or ""),
                "excerpt": summary[:200],
            }
        )

    groups = [entry["group"] for entry in signals]
    independent = independent_groups(groups)
    score = sum(entry["weight"] for entry in signals)
    # Two independent groups, or nothing. Field evidence is never sufficient by
    # itself: a form on one page is one observation, not a supported entity.
    supported = bool(pages) and len(independent) >= 2

    if supported:
        basis = "inferred"
        confidence = inferred_confidence(len(independent), score)
        explanation = (
            f"{len(independent)} independent signal groups agree ({', '.join(independent)})"
            + (
                "; field names come only from an authoring form that was recorded"
                if fields
                else "; no authoring control was recorded, so this is a page family, not a table"
            )
        )
    else:
        basis = "unknown"
        confidence = 0.0
        explanation = (
            "only one signal group matched and it is not a specific element, "
            "so this stays unsupported"
            + "; a route family alone is a weak entity candidate, not an entity"
        )

    evidence = [
        {"kind": entry["ref_kind"], "ref": entry["ref"], "page": entry["page_url"], "excerpt": entry["excerpt"]}
        for entry in signals
        if entry["ref"] and entry["page_url"]
    ]

    return {
        "id": f"ent.{name}",
        "name": name,
        "kind": "entity_hypothesis",
        "prefix": prefix,
        "basis": basis,
        "confidence": confidence,
        "signal_groups": groups,
        "independent_groups": independent,
        "supported": supported,
        "page_ids": sorted({str(page.get("id") or "") for page in pages if page.get("id")}),
        "routes": sorted({str(page.get("route") or "") for page in pages if page.get("route")}),
        "fields": fields,
        "unmapped_fields": unmapped,
        "authoring_forms": forms,
        # Evidence that a control exists -- the second rung of the ladder, not an
        # operation. Nothing was submitted, so nothing is claimed about storage.
        "write_affordance": {
            "observed": bool(forms),
            "forms": [entry["id"] for entry in forms if entry["id"]],
            "basis": "observed" if forms else "unknown",
            "note": (
                "an authoring form was recorded; it was never submitted, so no write "
                "operation is claimed"
                if forms
                else "no authoring form was observed on this family"
            ),
            "evidence": form_evidence,
        },
        # No request was observed storing anything, so every operation stays false.
        "crud_evidence": {"list": bool(pages), "create": False, "edit": False, "delete": False},
        "evidence": evidence,
        "signals": signals,
        "explanation": explanation,
    }


def candidates(pages, navigation=()):
    """Every entity hypothesis the evidence supports or hints at, sorted by name."""
    ordered = normalize_pages(pages)
    families = route_families(ordered)
    listings = listing_pages(ordered, route_family_routes(families))
    page_urls = {str(page.get("id") or ""): str(page.get("url") or "") for page in ordered}
    found = []
    for prefix, family_pages in sorted(families.items()):
        family_routes = {str(page.get("route") or "") for page in family_pages}
        entries = [item for item in listings if str(item[0].get("route") or "") in family_routes]
        candidate = _candidate(prefix, family_pages, entries, nav_matches(navigation, prefix), page_urls)
        if candidate is not None:
            found.append(candidate)
    return sorted(found, key=lambda item: item["name"])


def entities(pages, navigation=()):
    """The supported entities only: what Phase 3 may publish as ``spec.entities``."""
    return [candidate for candidate in candidates(pages, navigation) if candidate.get("supported")]
