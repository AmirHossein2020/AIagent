"""WebsiteSpec fixtures for the Phase 4 tests.

Two kinds of input, deliberately:

* **synthetic** specifications built through Phase 3's own builder from an
  inspection-shaped fixture, so the adapter is exercised against artifacts the real
  pipeline produces rather than against hand-written JSON that happens to fit;
* **real** Phase 3 artifacts on disk, loaded only when present, so the suite proves
  the transformation on actual python.org and mozilla.org output.

Phase 3 emits ``entities: []`` by design (entity inference belongs to a later
analyst), so the dashboard fixture adds an entity contract to an otherwise real
specification and then re-validates it. That keeps the "resources come only from
declared entities" rule honest: the fixture declares the entities, the adapter does
not invent them.
"""

import json
from pathlib import Path

from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED, evidence, fact
from site_spec import build_spec, validate_spec
from site_spec_tests import fixtures as fx

ROOT = Path(__file__).resolve().parent.parent

HOME = "https://docs.example.test/"
GUIDE = "https://docs.example.test/guides/"
API = "https://docs.example.test/api/"
CHANGELOG = "https://docs.example.test/changelog/"


def _nav(targets, css="header nav a"):
    return [fx.link(label, href, css=css) for label, href in targets]


def _page(url, title, sections, nav=(), **kwargs):
    return fx.page(url, title=title, sections=sections, nav_regions=nav, **kwargs)


def docs_spec():
    """A documentation site: four pages, no data surfaces, no backend."""
    links = [
        ("Home", HOME),
        ("Guides", GUIDE),
        ("API", API),
        ("Changelog", CHANGELOG),
        ("GitHub", "https://github.com/example/docs"),
    ]
    regions = [fx.nav_region("header nav", _nav(links)), fx.nav_region("footer", _nav([("Home", HOME)], css="footer a"), region="footer")]
    inspection = fx.inspection(
        [
            _page(
                HOME,
                "Example Docs",
                [fx.section("main .hero", heading="h1: Example Docs", role="hero", index=0, text_length=1800)],
                regions,
                canonical="/",
                depth=0,
                screenshot="shots/home.png",
            ),
            _page(
                GUIDE,
                "Guides | Example Docs",
                [fx.section("main .guide", heading="h1: Guides", index=0, text_length=1600)],
                regions,
                canonical="/guides/",
                depth=1,
                discovered_on=HOME,
            ),
            _page(
                API,
                "API | Example Docs",
                [fx.section("main .api", heading="h1: API reference", index=0, text_length=2400)],
                regions,
                canonical="/api/",
                depth=1,
                discovered_on=HOME,
            ),
            _page(
                CHANGELOG,
                "Changelog | Example Docs",
                [fx.section("main .log", heading="h1: Changelog", index=0, text_length=900)],
                regions,
                canonical="/changelog/",
                depth=1,
                discovered_on=HOME,
            ),
        ],
        origin="https://docs.example.test",
        requested_url=HOME,
        entry_url=HOME,
        skipped=[{"url": "https://docs.example.test/private/", "reason": "robots", "detail": "Disallow: /private/"}],
    )
    return build_spec(inspection)


def marketing_spec():
    """A marketing site: landing, about, contact, and a contact form with no backend evidence."""
    links = [("Home", HOME), ("About", "https://marketing.example.test/about/"), ("Contact", "https://marketing.example.test/contact/")]
    regions = [fx.nav_region("header nav", _nav(links))]
    contact_form = fx.form(
        controls=[
            fx.control(name="name", label="Name", required=True),
            fx.control(name="email", label="Email", type="email", required=True),
            fx.control(tag="textarea", name="message", label="Message"),
        ],
        action="https://marketing.example.test/contact/",
        method="POST",
        css="main form",
    )
    return build_spec(
        fx.inspection(
            [
                _page(
                    "https://marketing.example.test/",
                    "Acme — Make things",
                    [fx.section("main .hero", heading="h1: Make things", role="hero", index=0, text_length=1900)],
                    regions,
                    canonical="/",
                ),
                _page(
                    "https://marketing.example.test/about/",
                    "About | Acme",
                    [fx.section("main .about", heading="h1: About us", index=0, text_length=2000)],
                    regions,
                    canonical="/about/",
                    depth=1,
                    discovered_on="https://marketing.example.test/",
                ),
                fx.page(
                    "https://marketing.example.test/contact/",
                    title="Contact | Acme",
                    canonical="/contact/",
                    depth=1,
                    discovered_on="https://marketing.example.test/",
                    sections=[fx.section("main .contact", heading="h1: Contact", index=0)],
                    nav_regions=regions,
                    forms=[contact_form],
                ),
            ],
            origin="https://marketing.example.test",
            requested_url="https://marketing.example.test/",
            entry_url="https://marketing.example.test/",
        )
    )


def content_spec():
    """A content site: an index plus two identical-looking article pages."""
    links = [("Home", HOME), ("Article", f"{HOME}article-one/")]
    regions = [fx.nav_region("header nav", _nav(links))]
    article_sections = [fx.section("main article", tag="article", heading="h1: An article", index=0, text_length=3200)]
    return build_spec(
        fx.inspection(
            [
                _page(
                    HOME,
                    "The Example Journal",
                    [fx.section("main .index", heading="h1: Latest", index=0, text_length=1700)],
                    regions,
                    canonical="/",
                ),
                _page(HOME + "article-one/", "An article | Journal", article_sections, regions, canonical="/article-one/", depth=1, discovered_on=HOME),
                _page(HOME + "article-two/", "An article | Journal", article_sections, regions, canonical="/article-two/", depth=1, discovered_on=HOME),
            ],
            origin="https://docs.example.test",
            requested_url=HOME,
            entry_url=HOME,
        )
    )


def _entity(name, fields, surfaces, crud, pages, confidence=0.6):
    return {
        "name": name,
        "evidence_surfaces": surfaces,
        "crud_evidence": dict(crud),
        "basis": BASIS_INFERRED,
        "confidence": confidence,
        "page_ids": list(pages),
        "fields": fields,
    }


def _field(name, field_type, url, required=False, basis=BASIS_OBSERVED):
    entry = {"name": name, "type": field_type, "required": required, "basis": basis}
    if basis == BASIS_OBSERVED:
        entry["evidence"] = [evidence("selector", f"table th:contains({name})", page=url)]
    else:
        entry["confidence"] = 0.5
    return entry


def dashboard_spec():
    """A dashboard: real data surfaces with write affordances on two pages."""
    base = "https://dash.example.test/"
    links = [("Orders", base + "orders/"), ("Customers", base + "customers/")]
    regions = [fx.nav_region("header nav", _nav(links))]
    spec = build_spec(
        fx.inspection(
            [
                _page(
                    base + "orders/",
                    "Orders | Dash",
                    [fx.section("main .orders", heading="h1: Orders", index=0, text_length=1400)],
                    regions,
                    canonical="/orders/",
                    depth=1,
                    discovered_on=base,
                    forms=[fx.form(controls=[fx.control(name="reference"), fx.control(name="total", type="number")], action="/api/orders/", method="POST")],
                    tables=[fx.table(columns=("Reference", "Total"))],
                ),
                _page(
                    base + "customers/",
                    "Customers | Dash",
                    [fx.section("main .customers", heading="h1: Customers", index=0, text_length=1400)],
                    regions,
                    canonical="/customers/",
                    depth=1,
                    discovered_on=base,
                    tables=[fx.table(css="table.customers", columns=("Name", "Email"))],
                ),
            ],
            origin="https://dash.example.test",
            requested_url=base,
            entry_url=base,
        )
    )
    spec["entities"] = [
        _entity(
            "order",
            [
                _field("reference", "str", base + "orders/", required=True),
                _field("total", "decimal", base + "orders/", required=True),
            ],
            ["orders table", "new order form"],
            {"list": True, "create": True, "edit": True, "delete": True},
            ["page-orders"],
        ),
        _entity(
            "customer",
            [
                _field("name", "str", base + "customers/", required=True),
                _field("email", "str", base + "customers/"),
            ],
            ["customers table"],
            {"list": True, "create": True, "edit": False, "delete": False},
            ["page-customers"],
        ),
    ]
    assert validate_spec(spec).ok, validate_spec(spec).issues
    return spec


def read_only_surface_spec():
    """A dashboard page with a table but no write affordance: content, not a resource."""
    base = "https://readonly.example.test/"
    spec = build_spec(
        fx.inspection(
            [
                _page(
                    base,
                    "Report | Readonly",
                    [fx.section("main .report", heading="h1: Report", index=0, text_length=1200)],
                    canonical="/",
                    tables=[fx.table(columns=("Month", "Revenue"))],
                )
            ],
            origin="https://readonly.example.test",
            requested_url=base,
            entry_url=base,
        )
    )
    spec["entities"] = [
        _entity(
            "report_row",
            [_field("month", "str", base, required=True), _field("revenue", "decimal", base)],
            ["report table"],
            {"list": True, "create": False, "edit": False, "delete": False},
            ["page-root"],
        )
    ]
    assert validate_spec(spec).ok
    return spec


def unsupported_field_spec():
    """A write surface whose field types the domain contract cannot represent."""
    base = "https://custom.example.test/"
    spec = build_spec(
        fx.inspection(
            [
                _page(
                    base,
                    "Bookings | Custom",
                    [fx.section("main .bookings", heading="h1: Bookings", index=0)],
                    canonical="/",
                    forms=[fx.form(controls=[fx.control(name="slot")], action="/api/bookings/", method="POST")],
                )
            ],
            origin="https://custom.example.test",
            requested_url=base,
            entry_url=base,
        )
    )
    spec["entities"] = [
        _entity(
            "booking",
            [
                _field("slot", "timerange", base),
                _field("note", "text", base, basis=BASIS_INFERRED),
            ],
            ["booking form"],
            {"list": False, "create": True, "edit": False, "delete": False},
            ["page-root"],
        )
    ]
    assert validate_spec(spec).ok
    return spec


def unresolved_link_spec():
    """Navigation pointing at pages the crawler never inspected, plus an off-site link."""
    links = [
        ("Home", "https://a.test/"),
        ("Private", "https://a.test/private/"),
        ("Gone", "https://a.test/gone/"),
        ("Elsewhere", "https://other.test/"),
    ]
    regions = [fx.nav_region("header nav", [fx.link(label, href) for label, href in links])]
    return build_spec(
        fx.inspection(
            [
                fx.page(
                    "https://a.test/",
                    title="Link Site",
                    sections=[fx.section("main", heading="h1: Links")],
                    nav_regions=regions,
                    canonical="/",
                )
            ],
            origin="https://a.test",
            requested_url="https://a.test/",
            entry_url="https://a.test/",
            skipped=[{"url": "https://a.test/private/", "reason": "robots", "detail": "Disallow: /private/"}],
        )
    )


def missing_metadata_spec():
    """No title, no language, no meta description: the plan must say so."""
    return build_spec(
        fx.inspection(
            [fx.page(HOME, title=None, lang=None, meta_description=None, canonical=None)],
            origin="https://docs.example.test",
            requested_url=HOME,
            entry_url=HOME,
        )
    )


def speculative_purpose_spec():
    """A page whose structural signals never fire: purpose stays unknown."""
    return build_spec(
        fx.inspection(
            [
                fx.page(
                    HOME,
                    title="Small page",
                    sections=[fx.section("main .small", heading="", index=0, text_length=120, children=("p",))],
                    canonical="/",
                )
            ],
            origin="https://docs.example.test",
            requested_url=HOME,
            entry_url=HOME,
        )
    )


REAL_SPECS = {
    "python.org": ROOT / "f22_audit" / "python.org" / "spec" / "website_spec.json",
    "mozilla.org": ROOT / "f22_audit" / "mozilla.org" / "spec" / "website_spec.json",
    "python.org (live)": ROOT / "f22_audit" / "live_python" / "spec" / "website_spec.json",
    "mozilla.org (live)": ROOT / "f22_audit" / "live_mozilla" / "spec" / "website_spec.json",
}


def real_specs():
    """Real Phase 3 artifacts that exist on this checkout."""
    found = {}
    for label, path in REAL_SPECS.items():
        if path.exists():
            found[label] = json.loads(path.read_text(encoding="utf-8"))
    return found
