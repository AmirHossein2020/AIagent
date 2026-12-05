"""Inspection results shaped exactly like Phase 2 output, built in memory.

The builder is only worth anything if it copes with the shapes a real crawl
produces, so these helpers mirror ``site_inspection`` field names and reuse its
``fact``/``evidence`` constructors rather than inventing parallel ones. A test that
needs a broken site says so explicitly (``page(error=...)``), which is also how
partial inspection failures are exercised without a browser.

Nothing here contacts a server: the Phase 2 browser tests already prove the
inspector, and a spec test that needed Chromium would not be run.
"""

from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED, BASIS_UNKNOWN, evidence, fact

DEFAULT_UA = "AIDeveloper-SiteInspection/1.0 (+phase-2 test fixture)"


def observed(value, kind="selector", ref="html", page="", excerpt=""):
    return fact(value, BASIS_OBSERVED, evidence=[evidence(kind, ref, page=page, excerpt=excerpt)])


def unknown(note="not measured"):
    return fact("", BASIS_UNKNOWN, note=note)


def inferred(value, confidence=0.6, note="", page="", ref="html", kind="selector"):
    return fact(
        value,
        BASIS_INFERRED,
        confidence=confidence,
        evidence=[evidence(kind, ref, page=page)],
        note=note,
    )


def section(css, tag="section", heading="", role="content", index=0, text_length=400, link_count=2, children=("h2", "p")):
    return {
        "index": index,
        "tag": tag,
        "css": css,
        "heading": heading,
        "text_length": text_length,
        "link_count": link_count,
        "child_kinds": list(children),
        "has_form": False,
        "has_table": False,
        "has_image": False,
        "role": fact(
            role,
            BASIS_INFERRED,
            confidence=0.6,
            evidence=[evidence("selector", css or tag)],
            note="class/tag heuristic",
        ),
        "evidence": [evidence("selector", css or tag)],
    }


def link(text, href, css="nav a", visible=True, rel="", aria_label=""):
    return {
        "text": text,
        "href": href,
        "rel": rel,
        "aria_label": aria_label,
        "css": css,
        "in_nav": True,
        "visible": visible,
    }


def nav_region(css, links, region="nav"):
    return {"css": css, "region": region, "links": list(links)}


def control(tag="input", type="text", name="q", label="Search", **extra):
    item = {
        "tag": tag,
        "type": type,
        "name": name,
        "label": label,
        "required": bool(extra.get("required")),
        "disabled": bool(extra.get("disabled")),
        "placeholder": extra.get("placeholder", ""),
        "css": extra.get("css", f"form {tag}[name={name}]"),
    }
    for key in ("options", "rows", "cols", "button_label"):
        if key in extra:
            item[key] = extra[key]
    return item


def form(index=0, action="/search", method="GET", controls=(), css="form", submit_label="Search"):
    controls = list(controls)
    return {
        "index": index,
        "css": css,
        "method": method,
        "action": action,
        "enctype": "",
        "control_count": len(controls),
        "required_count": len([item for item in controls if item.get("required")]),
        "submit_label": submit_label,
        "controls": controls,
    }


def table(css="table.docs", columns=("Title", "Kind"), rows=(("Getting started", "Guide"),), caption=""):
    return {
        "css": css,
        "caption": caption,
        "columns": list(columns),
        "row_count": len(rows),
        "has_thead": True,
        "sample_row": list(rows[0]) if rows else [],
        "has_links": False,
    }


def item_list(css="ul.docs", item_count=6, in_nav=False, kind="ul", shape=("a",)):
    return {
        "index": 0,
        "css": css,
        "kind": kind,
        "item_count": item_count,
        "in_nav": in_nav,
        "item_shape": list(shape),
        "sample_item": "item",
        "has_links": True,
    }


def image(src, alt="", natural=(580, 164)):
    return {"src": src, "alt": alt, "alt_present": bool(alt), "natural": list(natural)}


def assets(images=(), stylesheets=("/static/site.css",), icons=(), font_faces=()):
    return {
        "image_count": len(images),
        "images": list(images),
        "images_without_alt": len([item for item in images if not item.get("alt")]),
        "stylesheets": list(stylesheets),
        "icons": list(icons),
        "background_images": [],
        "font_faces": list(font_faces),
        "svg_count": 0,
        "mirrored": False,
        "note": "references only",
        "stylesheet_evidence": [evidence("asset", href, page="") for href in stylesheets],
    }


def styles(palette=None, typography=None, samples=None, radii=None, media_queries=None):
    return {
        "palette": list(
            palette
            if palette is not None
            else [{"value": "rgb(34, 34, 34)", "uses": 91}, {"value": "#3355cc", "uses": 12}]
        ),
        "typography": list(
            typography if typography is not None else [{"value": "Fixture Sans, Arial, sans-serif", "uses": 231}]
        ),
        "samples": dict(
            samples
            if samples is not None
            else {
                "body": {
                    "font_size": "16px",
                    "font_weight": "400",
                    "font_family": "Fixture Sans, Arial, sans-serif",
                    "color": "rgb(34, 34, 34)",
                    "background_color": "rgb(255, 255, 255)",
                    "css": "body",
                },
                "h1": {
                    "font_size": "32px",
                    "font_weight": "700",
                    "font_family": "Fixture Sans, Arial, sans-serif",
                    "color": "rgb(17, 17, 17)",
                    "css": "h1",
                },
                "a": {
                    "font_size": "16px",
                    "font_weight": "400",
                    "font_family": "Fixture Sans, Arial, sans-serif",
                    "color": "rgb(51, 85, 204)",
                    "css": "a",
                },
            }
        ),
        "radii": list(radii if radii is not None else [{"value": "8px", "uses": 3}]),
        "media_queries": list(media_queries if media_queries is not None else ["(min-width: 40em)"]),
    }


def page(
    url,
    *,
    title=None,
    lang="en",
    meta_description="A fixture page.",
    canonical="/",
    depth=0,
    status=200,
    discovered_on="",
    sections=(),
    nav_regions=(),
    forms=(),
    tables=(),
    lists=(),
    page_assets=None,
    page_styles=None,
    interactions=None,
    links=None,
    responsive=None,
    unavailable=(),
    error="",
    screenshot="",
):
    """One inspected page in Phase 2's shape."""
    if error:
        return {
            "requested_url": url,
            "url": url,
            "error": error,
            "depth": depth,
            "discovered_on": discovered_on,
        }
    return {
        "requested_url": url,
        "url": url,
        "status": status,
        "depth": depth,
        "discovered_on": discovered_on,
        "elapsed_seconds": 0.42,
        "identity": {
            "title": observed(title, kind="page", ref=url, page=url, excerpt=title) if title else unknown("the page has no <title>"),
            "lang": observed(lang, kind="page", ref=url, page=url, excerpt="<html lang>") if lang else unknown("no lang attribute"),
            "meta_description": (
                observed(meta_description, ref='meta[name="description"]', page=url) if meta_description else unknown("no meta description")
            ),
            "canonical_url": observed(canonical, ref='link[rel="canonical"]', page=url) if canonical else unknown("no canonical link"),
        },
        "structure": {
            "landmarks": [],
            "heading_outline": {
                "items": [
                    {"level": 1, "text": heading[4:]}
                    for heading in [item.get("heading", "") for item in sections]
                    if heading.startswith("h1:")
                ]
            },
            "sections": list(sections),
            "section_container": "main",
            "nav_regions": list(nav_regions),
            "dom": {"element_count": 120},
            "rendering": {"horizontal_overflow": False},
        },
        "forms": list(forms),
        "controls": [control for form_item in forms for control in form_item.get("controls") or []],
        "tables": list(tables),
        "lists": list(lists),
        "assets": page_assets if page_assets is not None else assets(),
        "styles": page_styles if page_styles is not None else styles(),
        "interactions": interactions if interactions is not None else {"counts": {"buttons": 2, "details": 0}, "candidates": []},
        "links": links if links is not None else {"total": 12, "internal": 9, "external_hosts": ["example.com"]},
        "responsive": list(responsive if responsive is not None else [{"viewport": [1280, 900], "overflow": False}]),
        "screenshot": screenshot,
        "content_type": "text/html; charset=utf-8",
        "body_bytes": 20480,
        "redirects": [],
        "console_errors": [],
        "failed_requests": [],
        "unavailable": list(unavailable),
    }


def inspection(
    pages,
    *,
    origin="https://example.test",
    requested_url="https://example.test/",
    entry_url="https://example.test/",
    skipped=(),
    errors=(),
    limits_hit=(),
    started_at="2026-11-15T10:00:00+00:00",
    finished_at="2026-11-15T10:00:09+00:00",
    blocked_requests=(),
    max_pages=12,
    max_depth=2,
):
    """A whole inspection result, including the failure bookkeeping."""
    return {
        "inspection_version": "1.0",
        "requested_url": requested_url,
        "entry_url": entry_url,
        "origin": origin,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": 9.0,
        "limits": {
            "max_pages": max_pages,
            "max_depth": max_depth,
            "deadline_seconds": 180.0,
            "user_agent": DEFAULT_UA,
            "headless": True,
        },
        "limits_hit": list(limits_hit),
        "notes": [],
        "robots": {"present": True, "disallowed": []},
        "summary": {},
        "pages": list(pages),
        "skipped": list(skipped),
        "blocked_requests": list(blocked_requests),
        "rebinds": [],
        "errors": list(errors),
    }


# --- B2.3.1: evidence that may (and may not) become an entity -----------
POSTS = "https://example.test/posts/"


def journal_regions():
    return [
        nav_region(
            "header nav",
            [link("Home", HOME, css="header nav a"), link("Posts", POSTS, css="header nav a")],
        )
    ]


def authoring_form_site():
    """A content family with a recorded editor form.

    The editor's own labels say it creates a post, which is the only thing that may
    name fields. Two independent groups support the family (two sibling routes and a
    repeated listing), so the entity is publishable; the form itself is still only an
    affordance, because it was never submitted.
    """
    editor = form(
        controls=[
            control(name="title", label="Title", required=True),
            control(name="slug", label="Slug"),
            control(name="body", label="Body"),
        ],
        action="/posts/new/",
        method="POST",
        css="main form.editor",
        submit_label="Create post",
    )
    return inspection(
        [
            page(
                HOME,
                title="The Journal",
                canonical="/",
                sections=[section("main .hero", heading="h1: The Journal", role="hero", index=0)],
                nav_regions=journal_regions(),
            ),
            page(
                POSTS,
                title="Posts | The Journal",
                canonical="/posts/",
                depth=1,
                discovered_on=HOME,
                sections=[section("main .posts", heading="h1: Posts", index=0)],
                nav_regions=journal_regions(),
                lists=[item_list(css="main ul.posts", item_count=8)],
            ),
            page(
                POSTS + "new/",
                title="New post | The Journal",
                canonical="/posts/new/",
                depth=2,
                discovered_on=POSTS,
                sections=[section("main .editor", heading="h1: New post", index=0)],
                nav_regions=journal_regions(),
                forms=[editor],
            ),
        ],
        origin="https://example.test",
        requested_url=HOME,
        entry_url=HOME,
    )


def product_cards_site():
    """Forty repeated product cards on one catalogue page.

    A card grid shows what a record looks like; it is not a form, not a route
    family, and not evidence of storage. Nothing here may become an entity.
    """
    return inspection(
        [
            page(
                HOME,
                title="Card Shop",
                canonical="/",
                sections=[section("main .hero", heading="h1: Card Shop", role="hero", index=0)],
                nav_regions=[nav_region("header nav", [link("Home", HOME, css="header nav a")])],
                lists=[item_list(css="main ul.products", item_count=40)],
            )
        ],
        origin="https://example.test",
        requested_url=HOME,
        entry_url=HOME,
    )


def navigation_only_site():
    """Menus, breadcrumbs and route links, and nothing else.

    Navigation proves destinations exist. No route family, no repeated structure and
    no authoring control means no entity.
    """
    targets = [
        ("Home", HOME),
        ("About", HOME + "about/"),
        ("Pricing", HOME + "pricing/"),
        ("Docs", HOME + "docs/"),
        ("Changelog", HOME + "changelog/"),
    ]
    regions = [nav_region("header nav", [link(label, href, css="header nav a") for label, href in targets])]
    menu = [nav_region("footer", [link("Privacy", HOME + "privacy/", css="footer a")], region="footer")]
    pages = []
    for index, (label, href) in enumerate(targets):
        pages.append(
            page(
                href,
                title=f"{label} | Link Site",
                canonical="/" if index == 0 else href[len(HOME) - 1 :],
                depth=0 if index == 0 else 1,
                discovered_on="" if index == 0 else HOME,
                sections=[section("main .body", heading=f"h1: {label}", index=0, text_length=600)],
                nav_regions=regions + (menu if index else []),
            )
        )
    return inspection(
        pages,
        origin="https://example.test",
        requested_url=HOME,
        entry_url=HOME,
        skipped=[{"url": HOME + "privacy/", "reason": "depth", "detail": "beyond depth 2"}],
    )


# --- ready-made sites ----------------------------------------------------
HOME = "https://example.test/"
ABOUT = "https://example.test/about/"
DOCS = "https://example.test/docs/"

PRIMARY_LINKS = [
    link("Home", "https://example.test/", css="header nav a"),
    link("About", "https://example.test/about/", css="header nav a"),
    link("Docs", "https://example.test/docs/", css="header nav a"),
    link("External", "https://example.com/elsewhere", css="header nav a"),
]

FOOTER_LINKS = [
    link("Privacy", "https://example.test/privacy/", css="footer a"),
    link("Contact", "https://example.test/contact/", css="footer a"),
]


def shared_regions():
    """The header/footer a real site repeats on every page."""
    return [
        nav_region("header nav", PRIMARY_LINKS, region="nav"),
        nav_region("footer", FOOTER_LINKS, region="footer"),
    ]


def multi_page_site():
    """Home, About, Docs: one shared header/footer, distinct bodies."""
    return inspection(
        [
            page(
                HOME,
                title="Fixture Documentation Site",
                canonical="/",
                depth=0,
                sections=[
                    section("main .hero", heading="h1: Fixture Documentation Site", role="hero", index=0, text_length=1900),
                    section("main .features", heading="h2: What is tested here", index=1),
                    section("footer", tag="footer", role="footer", index=2, text_length=120),
                ],
                nav_regions=shared_regions(),
                forms=[form(controls=[control(label="Search the docs")], css="header form")],
                lists=[item_list(css="main ul.features", item_count=4, in_nav=False)],
                screenshot="shots/home.png",
            ),
            page(
                ABOUT,
                title="About | Fixture Documentation Site",
                canonical="/about/",
                depth=1,
                discovered_on=HOME,
                sections=[
                    section("main .about", heading="h1: About this fixture", role="content", index=0, text_length=1800),
                    section("footer", tag="footer", role="footer", index=1, text_length=120),
                ],
                nav_regions=shared_regions(),
                screenshot="shots/about.png",
            ),
            page(
                DOCS,
                title="Docs | Fixture Documentation Site",
                canonical="/docs/",
                depth=1,
                discovered_on=HOME,
                sections=[
                    section("main .docs", heading="h2: Documents", role="content", index=0, text_length=1200),
                    section("footer", tag="footer", role="footer", index=1, text_length=120),
                ],
                nav_regions=shared_regions(),
                tables=[table()],
                screenshot="shots/docs.png",
            ),
        ],
        skipped=[
            {"url": "https://example.test/privacy/", "reason": "depth", "detail": "beyond depth 2"},
            {"url": "https://example.test/contact/", "reason": "page_limit", "detail": "page budget reached"},
        ],
    )


def single_page_site():
    """One page: no cross-page evidence exists, and none may be invented."""
    return inspection(
        [
            page(
                HOME,
                title="Single Page Fixture",
                canonical="/",
                sections=[section("main .hero", heading="h1: Single Page Fixture", role="hero", index=0)],
                nav_regions=[nav_region("header nav", PRIMARY_LINKS[:2])],
                screenshot="shots/only.png",
            )
        ]
    )
