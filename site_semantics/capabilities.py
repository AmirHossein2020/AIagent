"""Capability detection: affordances observed, behaviour left unknown.

The single most important idea in this module is that an affordance and the
server behaviour it implies are two different findings:

    add-to-cart button  ->  OBSERVED
    persistent cart     ->  ESSENTIAL_PRODUCT_REQUIREMENT (needs approval)
    payment processing  ->  UNKNOWN_UNSUPPORTED

Requirements are never detected; they are *derived from a product intent plus an
approved assumption*. ``capabilities.detect`` classifies what the page shows and
records the requirement candidates; only ``assumptions`` can promote a
requirement to something that may be built.
"""

import re

from core.domain import NAME_RE, snake
from site_semantics import classify, entities, signals as catalogue

ELEMENT_REF_CHANNELS = {"interaction": "selector", "form": "form", "control": "form", "navigation": "link"}

# Signals that describe the *kind* of publication rather than a capability. They
# are matched for intent and counter-evidence, never promoted to a capability.
CONTEXT_SIGNALS = ("S_DATED_ROUTES",)


def _value(fact):
    return classify._value(fact)


def _forms(plan):
    for page in classify.pages(plan):
        for form in page.get("forms") or []:
            yield page, form


def _controls(plan):
    for page, form in _forms(plan):
        for control in form.get("controls") or []:
            yield page, form, control


def _push(hits, hit):
    if hit is not None:
        hits.append(hit)


# --------------------------------------------------------------- detectors
def _uniform_listing_hits(plan, index):
    family_routes = {
        str(page.get("route"))
        for family_pages in entities.route_families(plan).values()
        for page in family_pages
    }
    hits = []
    for page in classify.pages(plan):
        best = 0
        for collection in page.get("collections") or []:
            best = max(best, int(collection.get("row_count") or 0))
        route = str(page.get("route") or "")
        if best >= 6 or (best >= 4 and route in family_routes):
            _push(
                hits,
                classify.structural_hit(
                    index,
                    "S_UNIFORM_LISTING",
                    "page",
                    str(page.get("url") or route),
                    str(page.get("id")),
                    matched=f"{best} items",
                    excerpt=route,
                ),
            )
    return hits


def _price_hits(plan, index):
    pattern = catalogue.price_pattern()
    hits = []
    for page in classify.pages(plan):
        page_id = str(page.get("id") or "")
        url = str(page.get("url") or page.get("route") or "")
        texts = []
        for candidate in (page.get("interactions") or {}).get("candidates") or []:
            label = str(candidate.get("label") or "")
            if label:
                texts.append((label, str(candidate.get("css") or "") or url, "selector"))
        for form in page.get("forms") or []:
            for control in form.get("controls") or []:
                label = " ".join(
                    part for part in (control.get("label"), control.get("name")) if part
                )
                if label:
                    texts.append((label, str(form.get("action") or f"form#{form.get('id')}"), "form"))
        for text, reference, kind in texts:
            match = pattern.search(text)
            if not match:
                continue
            _push(
                hits,
                classify.structural_hit(
                    index, "S_PRICE", kind, reference, page_id, matched=match.group(0), excerpt=text
                ),
            )
            break
    return hits


def _date_control_hits(plan, index):
    hits = []
    date_types = {"date", "datetime-local", "time", "month"}
    date_words = re.compile(r"check[- ]?in|check[- ]?out|arrival|departure|تاریخ|ورود|خروج", re.IGNORECASE)
    for page, form in _forms(plan):
        controls = form.get("controls") or []
        typed = [
            control
            for control in controls
            if str(control.get("type") or "").lower() in date_types
            or date_words.search(str(control.get("label") or ""))
        ]
        if len(typed) < 2:
            continue
        reference = str(form.get("action") or f"form#{form.get('id')}")
        _push(
            hits,
            classify.structural_hit(
                index,
                "S_DATE_CONTROLS",
                "form",
                reference,
                str(page.get("id")),
                matched=f"{len(typed)} date controls",
                excerpt=str(form.get("submit_label") or ""),
            ),
        )
    return hits


def _email_control_hits(plan, index):
    hits = []
    for page, form, control in _controls(plan):
        control_type = str(control.get("type") or "").lower()
        name = str(control.get("name") or "").lower()
        if control_type != "email" and "email" not in name and "mail" not in name:
            continue
        reference = str(form.get("action") or f"form#{form.get('id')}")
        _push(
            hits,
            classify.structural_hit(
                index,
                "S_EMAIL_CONTROL",
                "form",
                reference,
                str(page.get("id")),
                matched=name or control_type,
                excerpt=str(control.get("label") or ""),
            ),
        )
    return hits


def _search_form_hits(plan, index):
    hits = []
    pattern = re.compile(r"search|query|جستجو|جست‌وجو", re.IGNORECASE)
    for page, form in _forms(plan):
        action = str(form.get("action") or "")
        if not action or not pattern.search(action):
            continue
        _push(
            hits,
            classify.structural_hit(
                index,
                "S_SEARCH_FORM",
                "form",
                action,
                str(page.get("id")),
                matched=action,
                excerpt=str(form.get("submit_label") or ""),
            ),
        )
    return hits


def _detail_route_family_hits(plan, index):
    """One hit per page in a repeated route family."""
    hits = []
    for prefix, family_pages in entities.route_families(plan).items():
        if len(family_pages) < 2:
            continue
        for page in family_pages:
            _push(
                hits,
                classify.structural_hit(
                    index,
                    "S_PRODUCT_DETAIL_FAMILY",
                    "page",
                    str(page.get("url") or page.get("route")),
                    str(page.get("id")),
                    matched=prefix,
                    excerpt=str(page.get("route") or ""),
                ),
            )
    return hits


STRUCTURAL = {
    "uniform_listing": _uniform_listing_hits,
    "priced_label": _price_hits,
    "date_controls": _date_control_hits,
    "email_control": _email_control_hits,
    "search_form": _search_form_hits,
    "detail_route_family": _detail_route_family_hits,
}


def _structural_hits(plan, index):
    hits = []
    for detector in STRUCTURAL.values():
        hits.extend(detector(plan, index))
    return hits


# ------------------------------------------------------------------ analyse
def _intent(plan, index, hits):
    """Signals that say *what kind of product this is*, not what it stores."""
    add_to_cart = [hit for hit in hits if hit.group == "commerce_affordance"]
    commerce_cta = [hit for hit in hits if hit.group in ("commerce_intent", "pricing")]
    booking = [hit for hit in hits if hit.group == "booking_affordance"]
    dated = [hit for hit in hits if hit.group == "editorial_routes"]
    return {
        "commerce": bool(add_to_cart or commerce_cta),
        "cart_affordance": bool(add_to_cart),
        "booking": bool(booking),
        "editorial": bool(dated),
    }


def _capability(capability_id, verdict, *, explanation="", kind=None, counters=(), pages=()):
    label = catalogue.CAPABILITY_LABELS.get(capability_id, capability_id)
    classification = verdict["classification"]
    return {
        "id": capability_id,
        "name": capability_id.split(".", 1)[-1],
        "label": label,
        "kind": kind or catalogue.CAPABILITY_KIND.get(capability_id, "behaviour"),
        "classification": classification,
        "basis": classify.BASIS_OF[classification],
        "confidence": verdict["confidence"],
        "signal_groups": verdict["signal_groups"],
        "evidence": verdict["evidence"],
        "page_ids": sorted({page for page in pages if page}),
        "signals": [dict(entry) for entry in verdict.get("signals") or []],
        "explanation": explanation or verdict["explanation"],
        "counters": list(counters),
    }


def _requirement(
    capability_id,
    *,
    status,
    explanation,
    assumption_id="",
    counters=(),
    evidence=(),
    permitted_resources=(),
):
    return {
        "id": capability_id,
        "name": capability_id.split(".", 1)[-1],
        "label": catalogue.CAPABILITY_LABELS.get(capability_id, capability_id),
        "kind": "requirement",
        "classification": classify.ESSENTIAL_PRODUCT_REQUIREMENT
        if status != "unsupported"
        else classify.UNKNOWN_UNSUPPORTED,
        "basis": "inferred" if status != "unsupported" else "unknown",
        "confidence": classify.CONFIDENCE_ESSENTIAL if status != "unsupported" else classify.CONFIDENCE_UNKNOWN,
        "signal_groups": [],
        "evidence": list(evidence),
        "page_ids": [],
        "signals": [],
        "explanation": explanation,
        "requires_assumption": status != "unsupported",
        "assumption_id": assumption_id,
        "assumption_status": status,
        "permitted_resources": [str(item) for item in permitted_resources],
        "counters": list(counters),
    }


def detect(plan, index, ledger=None):
    """All capability findings for a plan, deterministically ordered."""
    channels = classify.build_channels(plan)
    hits = []
    for capability_id, signal_ids in sorted(catalogue.CAPABILITY_SIGNALS.items()):
        hits.extend(classify.text_hits(index, channels, signal_ids))
    hits.extend(classify.text_hits(index, channels, CONTEXT_SIGNALS))
    hits.extend(_structural_hits(plan, index))

    intent = _intent(plan, index, hits)
    counters = []
    if intent["commerce"] and intent["editorial"]:
        counters.append(
            "editorial_routes_also_present: dated article routes coexist with commerce "
            "signals, so the site is not treated as a pure storefront"
        )
    if intent["commerce"] and intent["booking"]:
        counters.append("booking_affordances_also_present: commerce and booking signals coexist")

    capabilities = []
    for capability_id, signal_ids in sorted(catalogue.CAPABILITY_SIGNALS.items()):
        own = [hit for hit in hits if hit.signal in signal_ids]
        verdict = classify.evaluate(own)
        if not own:
            continue
        pages = [page for hit in own for page in hit.page_ids]
        capabilities.append(
            _capability(
                capability_id,
                verdict,
                counters=counters if capability_id.startswith(("cap.commerce", "cap.add")) else (),
                pages=pages,
            )
        )

    detected = {item["id"]: item for item in capabilities}
    requirements = []

    if intent["commerce"]:
        requirements.extend(
            _commerce_requirements(detected, ledger, counters)
        )
    if intent["booking"]:
        requirements.extend(_booking_requirements(detected, ledger))
    if "cap.account_authentication" in detected and "cap.user_content_write" in detected:
        requirements.append(
            _account_requirement(ledger, detected["cap.account_authentication"])
        )
    elif "cap.account_authentication" in detected:
        requirements.append(
            _requirement(
                "cap.account_persistence",
                status="unsupported",
                explanation=(
                    "a sign-in control was observed, but nothing showed per-account data, "
                    "so no account storage is claimed"
                ),
                evidence=detected["cap.account_authentication"]["evidence"],
            )
        )
    if "cap.cms_authoring" in detected:
        requirements.append(
            _approved_or_unsupported(
                "cap.cms_persistence",
                ledger,
                "an authoring control was observed; storing authored content is a product "
                "requirement, not an observation",
                detected["cap.cms_authoring"]["evidence"],
            )
        )
    if "cap.user_content_write" in detected:
        requirements.append(
            _approved_or_unsupported(
                "cap.user_content_persistence",
                ledger,
                "a visitor-content control was observed; keeping it needs a backend",
                detected["cap.user_content_write"]["evidence"],
            )
        )
    if "cap.newsletter_signup" in detected:
        requirements.append(
            _requirement(
                "cap.newsletter_delivery",
                status="unsupported",
                explanation=(
                    "a signup field was observed, but no delivery integration is visible from "
                    "the page; the reconstruction must not claim one"
                ),
                evidence=detected["cap.newsletter_signup"]["evidence"],
            )
        )
    if list(_forms(plan)):
        requirements.append(
            _requirement(
                "cap.form_submission",
                status="unsupported",
                explanation=(
                    "forms were described from the DOM and never submitted, so validation "
                    "behaviour and any server effect are unknown"
                ),
            )
        )

    capabilities.extend(requirements)
    capabilities.sort(key=lambda item: item["id"])
    return capabilities, intent, counters, hits


def _commerce_requirements(detected, ledger, counters):
    evidence = []
    for name in ("cap.add_to_cart", "cap.commerce_entry", "cap.catalog_routes"):
        if name in detected:
            evidence.extend(detected[name]["evidence"])
    out = []
    for capability_id in catalogue.COMMERCE_REQUIREMENTS:
        out.append(
            _approved_or_unsupported(
                capability_id,
                ledger,
                "the reference exposes a purchase journey, but its basket and orders were "
                "never exercised; keeping a cart and recording an order is a product "
                "requirement",
                evidence,
                counters=counters,
            )
        )
    out.append(
        _requirement(
            "cap.cart_state",
            status="unsupported",
            explanation=(
                "no basket state was observable: the inspection never added an item, so "
                "whether a cart survives a page load or a visit is unknown"
            ),
            evidence=evidence,
        )
    )
    for capability_id in catalogue.COMMERCE_OUT_OF_SCOPE:
        out.append(
            _approved_or_unsupported(
                capability_id,
                ledger,
                "nothing on the inspected pages shows a payment or shipping integration; "
                "authorising a cart does not authorise either",
                evidence,
                out_of_scope=True,
            )
        )
    return out


def _booking_requirements(detected, ledger):
    evidence = []
    for name in ("cap.availability_query",):
        if name in detected:
            evidence.extend(detected[name]["evidence"])
    return [
        _approved_or_unsupported(
            "cap.reservation_persistence",
            ledger,
            "an availability control was observed, but no reservation was made; recording a "
            "reservation is a product requirement",
            evidence,
        ),
        _requirement(
            "cap.availability_rules",
            status="unsupported",
            explanation=(
                "the availability answer itself is server behaviour; the inspected page only "
                "offers the question"
            ),
            evidence=evidence,
        ),
    ]


def _account_requirement(ledger, capability):
    return _approved_or_unsupported(
        "cap.account_persistence",
        ledger,
        "a sign-in control and a visitor-write control were both observed, so per-account "
        "storage is a plausible product requirement",
        capability["evidence"],
    )


def _approved_or_unsupported(
    capability_id, ledger, explanation, evidence, counters=(), out_of_scope=False
):
    approvals = ledger.approving(capability_id) if ledger is not None else []
    if approvals:
        assumption = approvals[0]
        return _requirement(
            capability_id,
            status="approved",
            explanation=explanation + f"; approved by {assumption.assumption_id}",
            assumption_id=assumption.assumption_id,
            counters=counters,
            evidence=evidence,
            # The capability's own resource mapping, never the free-text list a
            # caller put on the assumption: an approval narrows, it never adds.
            permitted_resources=catalogue.resources_for(capability_id),
        )
    # Out-of-scope features stay unknown rather than becoming requirements: a
    # shop does not require card payments to be a shop, so nothing about one
    # may be built without a separate approval.
    status = "unsupported" if out_of_scope else "unapproved"
    suffix = (
        "; no approved assumption permits it, and it is out of scope for this product"
        if out_of_scope
        else "; no approved assumption permits it"
    )
    return _requirement(
        capability_id,
        status=status,
        explanation=explanation + suffix,
        counters=counters,
        evidence=evidence,
    )


def validate_capability_ids(capabilities, path="$.capabilities"):
    """Every capability must exist in the catalogue (no invented features)."""
    problems = []
    for position, item in enumerate(capabilities or []):
        capability_id = str(item.get("id") or "")
        if capability_id not in catalogue.CAPABILITY_KIND:
            problems.append(
                (f"{path}[{position}].id", f"{capability_id!r} is not a known capability")
            )
        name = str(item.get("name") or "")
        if not CAPABILITY_NAME.match(name):
            problems.append((f"{path}[{position}].name", f"{name!r} is not a usable capability name"))
    return problems


CAPABILITY_NAME = re.compile(r"^[a-z][a-z0-9_]{1,39}$")


def resource_names(entries):
    """Entity names that may be proposed as resources (validated elsewhere)."""
    names = []
    for entry in entries or []:
        name = snake(str(entry.get("name") or ""))
        if NAME_RE.match(name):
            names.append(name)
    return sorted(set(names))
