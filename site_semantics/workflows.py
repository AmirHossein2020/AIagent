"""Workflow assembly.

A workflow is a sequence of steps the reference's interface implies. Only steps
that were actually inspected are marked observed; a step leading to a
destination that was never visited stays unobserved and the workflow is
``partial``. That distinction is the whole point: "detail page -> basket ->
checkout" is a complete story only when all three pages were seen.
"""

import re

from site_semantics import classify

CART_ROUTE = re.compile(r"(?:^|/)(?:cart|basket|bag|سبد)(?:/|$)", re.IGNORECASE)
CHECKOUT_ROUTE = re.compile(r"(?:^|/)(?:checkout|payment|پرداخت)(?:/|$)", re.IGNORECASE)
CONFIRM_ROUTE = re.compile(r"(?:^|/)(?:confirm|confirmation|thank-you|success|تایید)(?:/|$)", re.IGNORECASE)
ACCOUNT_ROUTE = re.compile(r"(?:^|/)(?:login|signin|sign-in|account|register|ورود)(?:/|$)", re.IGNORECASE)


def _route_index(plan):
    return {
        str(page.get("id")): str(page.get("route") or "")
        for page in classify.pages(plan)
    }


def _find_route(routes, pattern):
    for page_id, route in sorted(routes.items()):
        if pattern.search(route):
            return page_id, route
    return "", ""


def _step(order, kind, route, page_id="", observed=False, explanation=""):
    return {
        "order": order,
        "kind": kind,
        "route": route,
        "page_id": page_id,
        "observed": bool(observed and page_id),
        "classification": classify.OBSERVED if (observed and page_id) else classify.UNKNOWN_UNSUPPORTED,
        "explanation": explanation,
    }


def detect(plan, capabilities, index):
    """Workflow candidates derived from detected capabilities and routes."""
    by_id = {item["id"]: item for item in capabilities}
    routes = _route_index(plan)
    workflows = []

    listing_pages = [
        str(page.get("route") or "")
        for page in classify.pages(plan)
        if str((page.get("purpose") or {}).get("value") or "") == "listing"
        or max([int(collection.get("row_count") or 0) for collection in page.get("collections") or []] or [0]) >= 6
    ]
    if listing_pages:
        page_id = next(
            (
                str(page.get("id"))
                for page in classify.pages(plan)
                if str(page.get("route") or "") in listing_pages
            ),
            "",
        )
        step = _step(1, "listing", listing_pages[0], page_id, observed=True)
        citation = index.add_page(page_id, excerpt=listing_pages[0], signal="S_UNIFORM_LISTING") if page_id else ""
        workflows.append(
            _workflow(
                "wf.browse_listing",
                "browse a listing",
                [step],
                [citation] if citation else [],
                index,
                "a page renders a long, repeated list of items",
            )
        )

    if "cap.search" in by_id:
        action = ""
        page_id = ""
        for page in classify.pages(plan):
            for form in page.get("forms") or []:
                candidate = str(form.get("action") or "")
                if re.search(r"search|query|جستجو", candidate, re.IGNORECASE):
                    action = candidate
                    page_id = str(page.get("id"))
                    break
            if action:
                break
        steps = [_step(1, "search", action or "/search", page_id, observed=bool(action), explanation="a search control was observed")]
        if not action:
            steps.append(
                _step(
                    2,
                    "results",
                    "",
                    "",
                    observed=False,
                    explanation="no search results page was inspected",
                )
            )
        workflows.append(
            _workflow(
                "wf.search",
                "search the site",
                steps,
                by_id["cap.search"]["evidence"],
                index,
                "a search affordance is present",
            )
        )

    cart_page, cart_route = _find_route(routes, CART_ROUTE)
    checkout_page, checkout_route = _find_route(routes, CHECKOUT_ROUTE)
    if "cap.commerce_entry" in by_id or "cap.add_to_cart" in by_id:
        entry = "cap.add_to_cart" if "cap.add_to_cart" in by_id else "cap.commerce_entry"
        first_page = (by_id[entry]["page_ids"] or [""])[0]
        first_route = routes.get(first_page, "")
        steps = [_step(1, "product", first_route, first_page, observed=True)]
        steps.append(
            _step(
                2,
                "basket",
                cart_route,
                cart_page,
                observed=bool(cart_route),
                explanation=(
                    "a basket route was inspected"
                    if cart_route
                    else "no basket page was inspected, so the basket step is unknown"
                ),
            )
        )
        steps.append(
            _step(
                3,
                "checkout",
                checkout_route,
                checkout_page,
                observed=bool(checkout_route),
                explanation=(
                    "a checkout route was inspected"
                    if checkout_route
                    else "no checkout page was inspected, so completion is unknown"
                ),
            )
        )
        workflows.append(
            _workflow(
                "wf.purchase",
                "purchase an item",
                steps,
                by_id[entry]["evidence"],
                index,
                "the reference exposes a purchase entry point; later steps depend on pages this "
                "inspection did not visit",
            )
        )

    if "cap.availability_query" in by_id:
        confirm_page, confirm_route = _find_route(routes, CONFIRM_ROUTE)
        query_page = (by_id["cap.availability_query"]["page_ids"] or [""])[0]
        steps = [
            _step(1, "availability", routes.get(query_page, ""), query_page, observed=True),
            _step(
                2,
                "reservation",
                confirm_route,
                confirm_page,
                observed=bool(confirm_route),
                explanation=(
                    "a confirmation route was inspected"
                    if confirm_route
                    else "no confirmation page was inspected; the reservation step is unknown"
                ),
            ),
        ]
        workflows.append(
            _workflow(
                "wf.booking",
                "reserve a stay or slot",
                steps,
                by_id["cap.availability_query"]["evidence"],
                index,
                "an availability control was observed; whether a reservation is recorded is unknown",
            )
        )

    if "cap.newsletter_signup" in by_id:
        page_id = (by_id["cap.newsletter_signup"]["page_ids"] or [""])[0]
        steps = _newsletter_steps(plan, page_id)
        workflows.append(
            _workflow(
                "wf.newsletter",
                "subscribe to a newsletter",
                steps,
                by_id["cap.newsletter_signup"]["evidence"],
                index,
                "a signup field was observed; delivery is not visible from the page",
            )
        )

    if "cap.cms_authoring" in by_id:
        page_id = (by_id["cap.cms_authoring"]["page_ids"] or [""])[0]
        steps = [
            _step(1, "author", routes.get(page_id, ""), page_id, observed=True),
            _step(
                2,
                "publish",
                "",
                "",
                observed=False,
                explanation="the publish step was never performed, so its effect is unknown",
            ),
        ]
        workflows.append(
            _workflow(
                "wf.content_authoring",
                "author and publish content",
                steps,
                by_id["cap.cms_authoring"]["evidence"],
                index,
                "an authoring control was observed; publishing was not exercised",
            )
        )

    for workflow in workflows:
        workflow["derived_from"] = sorted(
            capability["id"] for capability in capabilities if capability["id"] in by_id
        )
    return sorted(workflows, key=lambda item: item["id"])


def _newsletter_steps(plan, page_id):
    for page in classify.pages(plan):
        if str(page.get("id")) != page_id:
            continue
        for form in page.get("forms") or []:
            controls = form.get("controls") or []
            if any(str(control.get("type") or "") == "email" for control in controls):
                return [
                    _step(1, "enter email", str(page.get("route") or ""), page_id, observed=True),
                    _step(
                        2,
                        "confirm",
                        "",
                        "",
                        observed=False,
                        explanation="the form was never submitted; confirmation behaviour is unknown",
                    ),
                ]
    return [
        _step(1, "enter email", "", page_id, observed=False, explanation="no email form was recorded"),
    ]


def _workflow(identifier, name, steps, evidence, index, explanation):
    complete = all(step["observed"] for step in steps)
    return {
        "id": identifier,
        "name": name,
        "kind": "workflow_candidate",
        "classification": classify.OBSERVED if complete else classify.UNKNOWN_UNSUPPORTED,
        "basis": "observed" if complete else "unknown",
        "confidence": 1.0 if complete else 0.0,
        "status": "complete" if complete else "partial",
        "steps": steps,
        "evidence": list(evidence),
        "explanation": explanation,
    }
