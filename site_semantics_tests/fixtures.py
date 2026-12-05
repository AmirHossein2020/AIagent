"""Fixtures for the semantic analysis tests.

Recorded fixtures come from this repository's own inspections. Anything that
could not be recorded from a real inspection is **synthetic test data**, built
here and labelled as such -- a booking reference has to exist to test the booking
rules, and inventing one is honest as long as it says so.
"""

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PLANS = {
    "dukadoll": ROOT / "f23_audit/dukadoll.com/website_plan.json",
    "books": ROOT / "f23_audit/books.toscrape.com/plan/website_plan.json",
    "blog": ROOT / "f23_audit/blog.python.org/website_plan.json",
    "docs": ROOT / "f23_audit/docs.python.org/tutorial/website_plan.json",
    "marketing": ROOT / "f22_audit/python.org/plan/website_plan.json",
}

SYNTHETIC_NOTICE = (
    "SYNTHETIC TEST DATA: hand-written to exercise a classification rule. "
    "It is not a recording of a real inspection."
)


def load(key):
    """The recorded plan, or ``None`` when this checkout does not carry it."""
    path = PLANS.get(key)
    if path is None or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def require(testcase, key):
    """Load a plan or skip the test, so a missing fixture never fails the suite."""
    plan = load(key)
    if plan is None:
        testcase.skipTest(f"fixture {key!r} is not present in this checkout")
    return plan


# --------------------------------------------------------------------- builders
def make_page(
    page_id,
    route,
    url,
    *,
    title="",
    purpose="",
    forms=(),
    collections=(),
    candidates=(),
    headings=(),
):
    page = {
        "id": page_id,
        "route": route,
        "url": url,
        "title": {"value": title, "basis": "observed", "evidence": [{"kind": "page", "ref": url}]}
        if title
        else {"value": "", "basis": "unknown"},
        "purpose": {"value": purpose, "basis": "inferred", "confidence": 0.5}
        if purpose
        else {"value": "", "basis": "unknown"},
        "sections": [
            {
                "order": index,
                "role": {"value": "content", "basis": "inferred", "confidence": 0.5},
                "heading": f"h2: {heading}",
                "text_length": 400,
                "link_count": 2,
            }
            for index, heading in enumerate(headings)
        ],
        "components": [],
        "forms": list(forms),
        "collections": list(collections),
        "assets": {"images": [], "stylesheets": [], "icons": []},
        "interactions": {"observed_counts": {}, "candidates": list(candidates)},
        "responsive": [],
        "screenshot": "",
    }
    return page


def make_form(form_id, action, controls, submit_label="", method="POST"):
    return {
        "id": form_id,
        "method": method,
        "action": action,
        "control_count": len(controls),
        "required_count": sum(1 for control in controls if control.get("required")),
        "submit_label": submit_label,
        "controls": list(controls),
    }


def control(name, control_type, label="", required=False, tag="input"):
    return {
        "tag": tag,
        "type": control_type,
        "name": name,
        "label": label or name.replace("_", " ").title(),
        "required": required,
        "disabled": False,
    }


def candidate(label, css="", kind="button", effect="unknown"):
    return {
        "kind": kind,
        "label": label,
        "css": css,
        "visible": True,
        "effect": {"value": effect, "basis": "inferred", "confidence": 0.4},
    }


def listing(kind="list:ul", rows=8, columns=()):
    return {"kind": kind, "columns": list(columns), "row_count": rows, "in_nav": False}


def plan(pages, *, url="https://example.test/", plan_id="wplan-test", unknowns=(), navigation=()):
    return {
        "plan_version": "1.0",
        "adapter": "website_plan/1.0",
        "source": {
            "plan_id": plan_id,
            "reconstruction_id": "rec-test",
            "url": url,
            "origin": url.rstrip("/"),
            "plan_version": "1.0",
            "spec_version": "1.0",
            "project_name": "Test Reference",
        },
        "project": {
            "name": "Test Reference",
            "project_type": "frontend_only",
            "type_basis": {"value": "frontend_only", "basis": "inferred", "confidence": 0.7},
            "title": {"value": "Test", "basis": "observed", "evidence": [{"kind": "page", "ref": url}]},
            "purpose": {"value": "", "basis": "unknown"},
            "language": {"value": "", "basis": "unknown"},
            "audience": {"value": "", "basis": "unknown"},
            "scope": {},
        },
        "pages": list(pages),
        "routes": [{"path": page["route"], "page_id": page["id"]} for page in pages],
        "navigation": {
            "primary": list(navigation),
            "footer": [],
            "unresolved": [],
            "external": [],
            "parents": {},
        },
        "components": [],
        "design": {"tokens": {}},
        "assets": {"images": [], "stylesheets": [], "icons": [], "fonts": [], "font_families": []},
        "resources": [],
        "resource_evidence": {},
        "unmapped_entities": {},
        "unknowns": list(unknowns),
        "unobserved_behaviour": [],
        "capabilities": {},
        "provenance_summary": {},
    }


# --------------------------------------------------------------- synthetic plans
def booking_plan():
    """SYNTHETIC: a hotel-shaped reference with an availability form."""
    booking_form = make_form(
        "form-booking",
        "https://booking.test/book",
        [
            control("check_in", "date", "Check-in", required=True),
            control("check_out", "date", "Check-out", required=True),
            control("guests", "select", "Guests", tag="select"),
        ],
        submit_label="Check availability",
    )
    pages = [
        make_page(
            "page-rooms",
            "/rooms",
            "https://booking.test/rooms",
            title="Rooms",
            purpose="listing",
            collections=[listing(rows=8)],
            headings=["Our rooms"],
        ),
        make_page(
            "page-rooms-deluxe",
            "/rooms/deluxe",
            "https://booking.test/rooms/deluxe",
            title="Deluxe room",
            headings=["Deluxe room"],
            candidates=[candidate("Book now", "main > button.book", effect="submit")],
        ),
        make_page(
            "page-book",
            "/book",
            "https://booking.test/book",
            title="Book",
            forms=[booking_form],
            headings=["Check availability"],
        ),
        make_page("page-about", "/about", "https://booking.test/about", title="About", headings=["About us"]),
    ]
    plan_dict = plan(pages, url="https://booking.test/")
    plan_dict["_fixture_note"] = SYNTHETIC_NOTICE
    return plan_dict


def search_post_plan():
    """The recorded documentation plan with its search forms switched to POST.

    Served by the search endpoint, a POST search form is still a search: the
    analyzer must not read the method as a write.
    """
    recorded = load("docs")
    if recorded is None:
        return None
    mutated = copy.deepcopy(recorded)
    for page in mutated.get("pages") or []:
        for form in page.get("forms") or []:
            form["method"] = "POST"
    mutated["_fixture_note"] = "DERIVED: recorded docs plan, every form method set to POST."
    return mutated


def contradicted_plan():
    """Dukadoll plus two dated article routes: commerce and editorial together."""
    recorded = load("dukadoll")
    if recorded is None:
        return None
    mutated = copy.deepcopy(recorded)
    mutated["pages"].extend(
        [
            make_page(
                "page-dated-one",
                "/2024/05/spring-notes",
                "https://dukadoll.com/2024/05/spring-notes",
                title="Spring notes",
                headings=["Spring notes"],
            ),
            make_page(
                "page-dated-two",
                "/2024/06/summer-notes",
                "https://dukadoll.com/2024/06/summer-notes",
                title="Summer notes",
                headings=["Summer notes"],
            ),
        ]
    )
    mutated["_fixture_note"] = "DERIVED: recorded dukadoll plan plus two synthetic dated routes."
    return mutated


def incomplete_plan():
    """SYNTHETIC: a single inspected page with every destination unvisited."""
    pages = [
        make_page(
            "page-home",
            "/",
            "https://thin.test/",
            title="Thin",
            headings=["Hello"],
            candidates=[candidate("Add to basket", "main > button")],
        )
    ]
    unknowns = [
        {"scope": "https://thin.test/shop", "reason": "page_limit", "detail": "", "impact": "not inspected"},
        {"scope": "https://thin.test/cart", "reason": "page_limit", "detail": "", "impact": "not inspected"},
    ]
    plan_dict = plan(pages, url="https://thin.test/", plan_id="wplan-thin", unknowns=unknowns)
    plan_dict["_fixture_note"] = SYNTHETIC_NOTICE
    return plan_dict


# ------------------------------------------------------------------ assumptions
# Site identities the recorded fixtures are bound to. An approval is only usable
# against the reference its ``site`` names.
SITE = {
    "dukadoll": "https://dukadoll.com",
    "booking": "https://booking.test",
    "blog": "https://blog.python.org",
    "thin": "https://thin.test",
}


def assumption(
    assumption_id,
    statement,
    permitted_capabilities,
    permitted_resources=(),
    *,
    scope="one generated reference product",
    site=SITE["dukadoll"],
    approved_by="owner",
    approved_at="2026-11-21T09:00:00Z",
    explicit_approval=True,
):
    return {
        "assumption_id": assumption_id,
        "statement": statement,
        "scope": scope,
        "site": site,
        "approved_by": approved_by,
        "approved_at": approved_at,
        "permitted_capabilities": list(permitted_capabilities),
        "permitted_resources": list(permitted_resources),
        "explicit_approval": explicit_approval,
    }


def cart_assumption(**overrides):
    values = {
        "assumption_id": "ASM-CART-01",
        "statement": "a generated shop must keep a cart and record the orders placed through it",
        "permitted_capabilities": ["cap.persistent_cart", "cap.order_creation"],
        "permitted_resources": ["order", "order_line"],
    }
    values.update(overrides)
    return assumption(**values)


def payment_assumption(**overrides):
    values = {
        "assumption_id": "ASM-PAY-01",
        "statement": "the generated shop must take card payments through a hosted checkout",
        "permitted_capabilities": ["cap.payment_processing"],
        "permitted_resources": ["payment"],
    }
    values.update(overrides)
    return assumption(**values)


def reservation_assumption(**overrides):
    values = {
        "assumption_id": "ASM-BOOK-01",
        "statement": "the generated booking product must record reservations and their dates",
        "permitted_capabilities": ["cap.reservation_persistence"],
        "permitted_resources": ["reservation"],
        "site": SITE["booking"],
    }
    values.update(overrides)
    return assumption(**values)
