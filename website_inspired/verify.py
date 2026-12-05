"""Browser evidence for a generated website: desktop, mobile and real interactions.

A generated site is a claim about behaviour, so every claim is exercised in Chromium
against the *built* bundle (``vite preview``), not against source files:

* each declared route renders its own page, with one ``h1`` and no stacked pages;
* the shared header, navigation and footer render everywhere, and clicking a
  navigation item navigates;
* an unknown route is answered by the site's own not-found page;
* the searchable surface on each page really filters the site's own data (exact
  expected counts are computed from the brief, not from what the page reports);
* filter chips narrow to one facet, sorting reorders, the bag counts and totals,
  the reading list saves, questions expand, forms validate and then confirm;
* at a phone viewport the layout does not overflow horizontally and the menu opens,
  navigates and closes;
* no request leaves for the reference host, nothing is embedded in an iframe, and no
  console error is produced;
* the site has its own identity: its brand is rendered, its accent token is applied,
  its body font is not the reference's, and none of the reference's longer headings
  appear as text.

    python -m website_inspired.verify f23_audit/books/website_brief.json \
        --project "output/Foxglove Books" --screenshots f23_audit/books/screenshots
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from website_plan.generate import GenerationError, serve_build, serve_frontend

PASSED, FAILED, SKIPPED = "passed", "failed", "skipped"
DESKTOP = {"width": 1280, "height": 900}
TABLET = {"width": 768, "height": 1024}
MOBILE = {"width": 390, "height": 844}


@dataclass
class Check:
    name: str
    status: str
    detail: str = ""

    def to_dict(self):
        return {"name": self.name, "status": self.status, "detail": self.detail}


@dataclass
class VerificationReport:
    project: str
    base_url: str
    checks: list = field(default_factory=list)
    pages: list = field(default_factory=list)
    screenshots: list = field(default_factory=list)

    def add(self, name, status, detail=""):
        self.checks.append(Check(name, status, detail))
        return self.checks[-1]

    @property
    def failures(self):
        return [check for check in self.checks if check.status == FAILED]

    @property
    def ok(self):
        return not self.failures

    def summary(self):
        counts = {}
        for check in self.checks:
            counts[check.status] = counts.get(check.status, 0) + 1
        return ", ".join(f"{value} {key}" for key, value in sorted(counts.items()))

    def to_dict(self):
        return {
            "project": self.project,
            "base_url": self.base_url,
            "ok": self.ok,
            "summary": self.summary(),
            "checks": [check.to_dict() for check in self.checks],
            "pages": list(self.pages),
            "screenshots": list(self.screenshots),
        }

    def to_markdown(self):
        lines = [
            f"# Browser verification: {self.project}",
            "",
            f"- served at `{self.base_url}`",
            f"- result: **{'PASSED' if self.ok else 'FAILED'}** ({self.summary()})",
            "",
            "| check | status | detail |",
            "|---|---|---|",
        ]
        for check in self.checks:
            detail = " ".join(str(check.detail).split()).replace("|", "\\|")
            lines.append(f"| {check.name} | {check.status} | {detail[:400]} |")
        if self.pages:
            lines += [
                "",
                "## Pages rendered",
                "",
                "| route | page id | document title | heading | desktop shot | mobile shot |",
                "|---|---|---|---|---|---|",
            ]
            for page in self.pages:
                lines.append(
                    "| `{route}` | `{page_id}` | {title} | {heading} | {desktop} | {mobile} |".format(
                        route=page.get("route", ""),
                        page_id=page.get("page_id", ""),
                        title=" ".join(str(page.get("document_title", "")).split())[:70] or "—",
                        heading=" ".join(str(page.get("heading", "")).split())[:70] or "—",
                        desktop=f"`{page['desktop']}`" if page.get("desktop") else "—",
                        mobile=f"`{page['mobile']}`" if page.get("mobile") else "—",
                    )
                )
        lines.append("")
        return "\n".join(lines)


# ------------------------------------------------------------------- helpers
def normalise(text):
    """The same folding the generated ``search.js`` does, so counts are comparable."""
    import unicodedata

    lowered = str(text or "").lower()
    return "".join(
        character
        for character in unicodedata.normalize("NFD", lowered)
        if not unicodedata.combining(character)
    )


def matches(haystack, query):
    wanted = normalise(query).strip()
    if not wanted:
        return True
    text = normalise(haystack)
    return all(term in text for term in wanted.split())


def _hex_to_rgb(value):
    match = re.fullmatch(r"#([0-9a-f]{6})", str(value or "").strip().lower())
    if not match:
        return None
    digits = match.group(1)
    return tuple(int(digits[index : index + 2], 16) for index in (0, 2, 4))


def _rgb_string(colour):
    return f"rgb({colour[0]}, {colour[1]}, {colour[2]})" if colour else ""


def _hue(colour):
    red, green, blue = (channel / 255 for channel in colour)
    high, low = max(red, green, blue), min(red, green, blue)
    delta = high - low
    if delta == 0:
        return 0.0
    if high == red:
        hue = ((green - blue) / delta) % 6
    elif high == green:
        hue = (blue - red) / delta + 2
    else:
        hue = (red - green) / delta + 4
    return hue * 60


def _page_with(brief, kind):
    page, _section_ = _page_and_section(brief, kind)
    return page


def _section(page, kind, prefer_items=False):
    sections = [section for section in page.get("sections") or [] if section.get("kind") == kind]
    if not sections:
        return None
    if prefer_items:
        # A page can carry a "featured" strip and the full listing; the listing is the
        # surface with the controls, so it is the one to exercise.
        return max(sections, key=lambda section: len(section.get("items") or []))
    return sections[0]


def _page_and_section(brief, kind, prefer_items=True):
    best = (None, None)
    for page in brief["site"]["pages"]:
        section = _section(page, kind, prefer_items)
        if section is None:
            continue
        if best[1] is None or len(section.get("items") or []) > len(best[1].get("items") or []):
            best = (page, section)
    return best


def _items(page, kind):
    section = _section(page, kind)
    return (section or {}).get("items") or []


def _url(base, route):
    return f"{base}/#{route}"


def _console_collector(page):
    errors, requests = [], []

    def on_console(message):
        if message.type == "error":
            errors.append(message.text)

    def on_pageerror(error):
        errors.append(f"pageerror: {error}")

    def on_request(request):
        requests.append(request.url)

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("request", on_request)
    return errors, requests


def _text(page, selector="body"):
    try:
        return page.inner_text(selector)
    except Exception:  # noqa: BLE001 - a missing node reads as no text
        return ""


def _shot(page, directory, name, full_page=False):
    if not directory:
        return ""
    target = Path(directory) / f"{name}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(target), full_page=full_page)
    return target.as_posix()


def _go(page, base, route, page_id=None):
    page.goto(_url(base, route), wait_until="load")
    if page_id:
        page.wait_for_selector(f'main[data-page-id="{page_id}"]', timeout=10_000)


# -------------------------------------------------------------- check groups
def _page_with_kind(brief, kind, layout=None):
    for page in brief["site"]["pages"]:
        if layout and page.get("layout") != layout:
            continue
        for section in page.get("sections") or []:
            if section.get("kind") == kind:
                return page, section
    return None, None


def check_editorial(page, base, brief, report, screenshots):
    """An editorial site is a publication: listing -> story -> related story."""
    target, article = _page_with_kind(brief, "article", "editorial")
    if not target or not article:
        report.add("story renders as an article", SKIPPED, "this site is not editorial")
        return
    _go(page, base, target["route"], target["id"])
    h1 = page.eval_on_selector_all("h1", "nodes => nodes.map((n) => n.textContent.trim())")
    meta = page.query_selector("[data-article-meta]")
    sample = page.query_selector("[data-sample-note]")
    report.add(
        "story renders as an article",
        PASSED if h1 and h1[0] == article["title"] else FAILED,
        f"h1 = {h1[:1]}, brief title = {article['title']!r}",
    )
    report.add(
        "article carries sample-labelled metadata",
        PASSED if meta and sample else FAILED,
        f"meta: {meta is not None}, sample label: {sample is not None}",
    )
    blocks = page.eval_on_selector_all(
        ".article-body__content > *", "nodes => nodes.map((n) => n.className)"
    )
    report.add(
        "article body renders its structured blocks",
        PASSED if len(blocks) >= len(article["blocks"]) else FAILED,
        f"{len(blocks)} rendered block(s) for {len(article['blocks'])} in the brief",
    )

    related = page.query_selector("[data-related-link]")
    if related:
        destination = related.get_attribute("data-related-link")
        related.click()
        page.wait_for_timeout(250)
        route_now = page.evaluate("() => window.location.hash.replace(/^#/, '')")
        report.add(
            "related story links navigate",
            PASSED if route_now == destination else FAILED,
            f"clicked {destination!r}, hash is {route_now!r}",
        )
    else:
        report.add("related story links navigate", SKIPPED, "this story has no related section")

    # Listing -> detail is the core editorial journey.
    listing = next(
        (entry for entry in brief["site"]["pages"] if entry.get("layout") == "editorial" and entry["id"] == "stories"),
        None,
    )
    link = page.query_selector("[data-story-link]") if not listing else None
    if listing:
        _go(page, base, listing["route"], listing["id"])
        link = page.query_selector("[data-story-link]")
    if link:
        destination = link.get_attribute("data-story-link")
        expected = next(
            (item["route"] for page_ in brief["site"]["pages"]
             for section in page_.get("sections") or [] if section.get("kind") == "articles"
             for item in section.get("items") or [] if item.get("id") == destination),
            "",
        )
        link.click()
        page.wait_for_timeout(250)
        route_now = page.evaluate("() => window.location.hash.replace(/^#/, '')")
        report.add(
            "listing opens a story",
            PASSED if expected and route_now == expected else FAILED,
            f"story {destination!r} expected at {expected!r}, hash is {route_now!r}",
        )
    else:
        report.add("listing opens a story", SKIPPED, "no story listing on this site")

    topic_link = None
    topics_page = next(
        (entry for entry in brief["site"]["pages"] if any(s.get("kind") == "topics" for s in entry.get("sections") or [])),
        None,
    )
    if topics_page:
        _go(page, base, topics_page["route"], topics_page["id"])
        topic_link = page.query_selector("[data-topic-link]")
    if topic_link:
        destination = topic_link.get_attribute("data-topic-link")
        topic_link.click()
        page.wait_for_timeout(250)
        route_now = page.evaluate("() => window.location.hash.replace(/^#/, '')")
        count = int(page.get_attribute("[data-results-count]", "data-results-count") or 0)
        report.add(
            "topic navigation reaches a category listing",
            PASSED if route_now == destination and count > 0 else FAILED,
            f"clicked {destination!r}, hash {route_now!r}, {count} story(ies) listed",
        )
    else:
        report.add("topic navigation reaches a category listing", SKIPPED, "this site has no topic index")


def check_docs(page, base, brief, report):
    """A documentation site is a tree: sidebar, active state, code, pager."""
    target, _section = _page_with_kind(brief, "article", "docs")
    if not target:
        report.add("documentation sidebar navigates", SKIPPED, "this site is not documentation")
        return
    _go(page, base, target["route"], target["id"])
    links = page.eval_on_selector_all("[data-docs-link]", "nodes => nodes.map((n) => n.getAttribute('data-docs-link'))")
    report.add(
        "documentation sidebar lists the tree",
        PASSED if len(links) >= 4 else FAILED,
        f"{len(links)} sidebar links: {links[:6]}",
    )
    active = page.eval_on_selector_all(
        ".docs-nav__link--active", "nodes => nodes.map((n) => n.getAttribute('data-docs-link'))"
    )
    report.add(
        "sidebar marks the active page",
        PASSED if active == [target["id"]] else FAILED,
        f"active sidebar item(s): {active}, current page {target['id']!r}",
    )

    other = next((entry for entry in links if entry != target["id"]), "")
    if other:
        destination = next(
            entry["route"] for entry in brief["site"]["pages"] if entry["id"] == other
        )
        page.click(f'[data-docs-link="{other}"]')
        page.wait_for_timeout(250)
        route_now = page.evaluate("() => window.location.hash.replace(/^#/, '')")
        active_now = page.eval_on_selector_all(
            ".docs-nav__link--active", "nodes => nodes.map((n) => n.getAttribute('data-docs-link'))"
        )
        report.add(
            "sidebar link navigates and moves the active state",
            PASSED if route_now == destination and active_now == [other] else FAILED,
            f"clicked {other!r} -> {route_now!r}, active {active_now}",
        )

    _go(page, base, target["route"], target["id"])
    copy = page.query_selector("[data-copy-code]")
    if copy:
        before = copy.text_content().strip()
        copy.click()
        page.wait_for_timeout(150)
        after = page.text_content("[data-copy-code]").strip()
        report.add(
            "code block copies its contents",
            PASSED if after != before and after else FAILED,
            f"button label {before!r} -> {after!r}",
        )
        code_text = page.text_content("[data-code-language]")
        report.add(
            "code block carries readable code",
            PASSED if code_text and len(code_text) > 20 else FAILED,
            f"{len(code_text or '')} characters of code rendered",
        )
    else:
        report.add("code block copies its contents", FAILED, "no code block with a copy control on the docs page")

    _go(page, base, target["route"], target["id"])
    pager = page.query_selector('[data-pager="next"]')
    if pager:
        href = pager.get_attribute("href")
        pager.click()
        page.wait_for_timeout(250)
        route_now = page.evaluate("() => window.location.hash.replace(/^#/, '')")
        report.add(
            "previous/next pager navigates",
            PASSED if href and route_now == href.lstrip("#") else FAILED,
            f"next href {href!r}, hash {route_now!r}",
        )
    else:
        report.add("previous/next pager navigates", SKIPPED, "this page has no next link")


def check_internal_links(page, base, brief, report):
    """Every internal link the site renders must resolve to a declared route."""
    declared = {entry["route"] for entry in brief["site"]["pages"]}
    broken = []
    checked = 0
    for entry in brief["site"]["pages"]:
        _go(page, base, entry["route"], entry["id"])
        hrefs = page.eval_on_selector_all(
            "a[href^='#/']",
            "nodes => nodes.map((n) => n.getAttribute('href'))",
        )
        for href in hrefs:
            route = href.lstrip("#")
            checked += 1
            if route not in declared:
                broken.append((entry["route"], href))
    report.add(
        "no broken internal links",
        PASSED if not broken else FAILED,
        f"{checked} internal link(s) checked; broken: {broken[:4]}",
    )


def check_routes(page, base, brief, report, screenshots):
    routes = {page_["route"]: page_["id"] for page_ in brief["site"]["pages"]}
    rendered = {}
    for entry in brief["site"]["pages"]:
        page_id, route = entry["id"], entry["route"]
        try:
            _go(page, base, route, page_id)
        except Exception as error:  # noqa: BLE001 - a route that does not render is the finding
            report.add(
                f"route {route} renders {page_id}",
                FAILED,
                f"no main[data-page-id={page_id}] after loading {route}: {type(error).__name__}; "
                f"body starts {_text(page)[:120]!r}",
            )
            continue
        roots = page.eval_on_selector_all("main[data-page-id]", "nodes => nodes.length")
        h1 = page.eval_on_selector_all("h1", "nodes => nodes.map((n) => n.textContent.trim())")
        heading = h1[0] if h1 else ""
        title = page.title()
        rendered[page_id] = route
        desktop = _shot(page, screenshots, f"{page_id}-desktop", full_page=True)
        if desktop:
            report.screenshots.append(desktop)
        report.pages.append(
            {
                "route": route,
                "page_id": page_id,
                "document_title": title,
                "heading": heading,
                "desktop": desktop,
                "mobile": "",
            }
        )
        if roots != 1:
            report.add(f"route {route} renders {page_id}", FAILED, f"{roots} page roots rendered at once")
        elif len(h1) != 1:
            report.add(f"route {route} renders {page_id}", FAILED, f"{len(h1)} h1 elements: {h1[:3]}")
        else:
            report.add(f"route {route} renders {page_id}", PASSED, f"h1 = {heading!r}, <title> = {title!r}")
        first_kind = ((entry.get("sections") or [{}])[0] or {}).get("kind")
        if entry["title"] and heading and heading != entry["title"] and first_kind != "hero":
            report.add(
                f"route {route} heading matches the brief",
                FAILED,
                f"rendered {heading!r}, brief says {entry['title']!r}",
            )
    report.add(
        "all declared routes rendered",
        PASSED if len(rendered) == len(routes) else FAILED,
        f"{len(rendered)}/{len(routes)} routes rendered: {sorted(rendered)}",
    )
    return rendered


def check_layout(page, base, brief, report):
    home = brief["site"]["pages"][0]
    _go(page, base, home["route"], home["id"])
    counts = page.evaluate(
        """() => ({
            header: document.querySelectorAll('header.site-header').length,
            nav: document.querySelectorAll('header.site-header nav').length,
            footer: document.querySelectorAll('footer.site-footer').length,
            main: document.querySelectorAll('main').length,
        })"""
    )
    ok = counts == {"header": 1, "nav": 1, "footer": 1, "main": 1}
    report.add("shared layout renders", PASSED if ok else FAILED, str(counts))

    clicked = []
    for item in brief["site"]["nav"][1:4]:
        selector = f'a.nav-link[data-route="{item["route"]}"]'
        if not page.query_selector(selector):
            report.add(f"navigation link {item['route']}", FAILED, f"no header link for {item['route']}")
            continue
        page.click(selector)
        page.wait_for_selector(f'main[data-page-id="{next(p["id"] for p in brief["site"]["pages"] if p["route"] == item["route"])}"]')
        route_now = page.evaluate("() => window.location.hash.replace(/^#/, '')")
        clicked.append(item["route"])
        report.add(
            f"navigation link {item['route']}",
            PASSED if route_now == item["route"] else FAILED,
            f"clicked {item['route']}, hash is {route_now!r}",
        )
    report.add(
        "header navigation works",
        PASSED if clicked else FAILED,
        f"{len(clicked)} destination(s) reached by clicking: {clicked}",
    )

    page.goto(_url(base, "/nothing-here/"), wait_until="load")
    try:
        page.wait_for_selector('main[data-page-id="not-found"]', timeout=8_000)
        body = _text(page, "main")
        report.add(
            "unknown route",
            PASSED if "not on this site" in normalise(body) else FAILED,
            "the app answered an unknown route with its own not-found page",
        )
    except Exception:  # noqa: BLE001
        report.add("unknown route", FAILED, "no not-found page rendered for an unknown route")


def check_products(page, base, brief, report):
    target, section = _page_and_section(brief, "products")
    if not target or not section:
        report.add("catalogue lists every title", SKIPPED, "this site has no catalogue")
        return
    items = section["items"]
    _go(page, base, target["route"], target["id"])
    results = lambda: int(page.get_attribute("[data-results-count]", "data-results-count") or 0)  # noqa: E731

    report.add(
        "catalogue shows every title",
        PASSED if results() == len(items) else FAILED,
        f"{results()} of {len(items)} titles listed before filtering",
    )

    probe = items[0]
    query = probe["author"].split()[-1]
    expected = [
        item
        for item in items
        if matches(" ".join([item["name"], item["author"], item["category"], item["blurb"]]), query)
    ]
    page.fill('[data-search="products"]', query)
    page.wait_for_timeout(120)
    names = page.eval_on_selector_all("[data-product-id]", "nodes => nodes.map((n) => n.getAttribute('data-product-id'))")
    ok = results() == len(expected) and len(names) == len(expected)
    report.add(
        "catalogue search filters its own data",
        PASSED if ok else FAILED,
        f"query {query!r}: expected {len(expected)} title(s), page shows {results()} ({names})",
    )
    page.fill('[data-search="products"]', "zzzz-no-title")
    page.wait_for_timeout(120)
    empty = page.query_selector("[data-empty-state='products']") is not None
    report.add(
        "catalogue search explains an empty result",
        PASSED if empty and results() == 0 else FAILED,
        f"empty state present: {empty}, results: {results()}",
    )
    page.click("[data-empty-state='products'] button")
    page.wait_for_timeout(120)
    report.add(
        "catalogue empty state can be cleared",
        PASSED if results() == len(items) else FAILED,
        f"{results()} of {len(items)} titles after clearing",
    )

    if section.get("filters"):
        shelf = section["filters"][0]
        expected_shelf = [item for item in items if item["category"] == shelf]
        page.click(f'[data-shelf="{shelf}"]')
        page.wait_for_timeout(120)
        shelves = page.eval_on_selector_all(
            "[data-product-id]", "nodes => nodes.map((n) => n.getAttribute('data-product-shelf'))"
        )
        ok = results() == len(expected_shelf) and set(shelves) == {shelf}
        report.add(
            "catalogue filter narrows to one shelf",
            PASSED if ok else FAILED,
            f"shelf {shelf!r}: expected {len(expected_shelf)}, page shows {results()} with shelves {sorted(set(shelves))}",
        )
        page.click('[data-shelf=""]')
        page.wait_for_timeout(120)

    if section.get("sort"):
        cheapest = min(items, key=lambda item: item["price"])
        page.select_option('[data-sort="products"]', "price-asc")
        page.wait_for_timeout(120)
        first = page.eval_on_selector("[data-product-id]", "node => node.getAttribute('data-product-id')")
        report.add(
            "catalogue sorting reorders by price",
            PASSED if first == cheapest["id"] else FAILED,
            f"cheapest is {cheapest['id']} ({cheapest['price']}), first card is {first}",
        )
        page.select_option('[data-sort="products"]', "curated")
        page.wait_for_timeout(120)

    if section.get("cart"):
        first_item = items[0]
        page.click(f'[data-add-id="{first_item["id"]}"]')
        page.wait_for_timeout(120)
        count = page.get_attribute("[data-bag-count]", "data-bag-count")
        page.click(f'[data-add-id="{first_item["id"]}"]')
        page.wait_for_timeout(120)
        count_two = page.get_attribute("[data-bag-count]", "data-bag-count")
        summary = _text(page, "[data-bag-count]")
        expected_total = f"{section.get('currency', '£')}{(first_item['price'] * 2):.2f}"
        report.add(
            "bag counts added items",
            PASSED if count == "1" and count_two == "2" else FAILED,
            f"count after one add: {count}, after two: {count_two}",
        )
        report.add(
            "bag totals the items",
            PASSED if expected_total in summary else FAILED,
            f"summary {summary!r}, expected {expected_total!r}",
        )
        page.click(f'[data-bag-step="{first_item["id"]}:down"]')
        page.wait_for_timeout(120)
        count_after = page.get_attribute("[data-bag-count]", "data-bag-count")
        report.add(
            "bag quantity can be reduced",
            PASSED if count_after == "1" else FAILED,
            f"count after stepping one item down: {count_after}",
        )
        page.click("[data-bag-clear]")
        page.wait_for_timeout(120)
        cleared = page.get_attribute("[data-bag-count]", "data-bag-count")
        report.add(
            "bag can be emptied",
            PASSED if cleared == "0" else FAILED,
            f"count after emptying: {cleared}",
        )


def check_product_detail(page, base, brief, report):
    """A product card opens a real detail page and its bag is shared."""
    product_page = next(
        (
            page_record
            for page_record in brief["site"]["pages"]
            for section in page_record.get("sections") or []
            if section.get("kind") == "product"
        ),
        None,
    )
    if not product_page:
        report.add("product cards open a detail page", SKIPPED, "this site has no product detail page")
        return
    item = next(section["product"] for section in product_page["sections"] if section.get("kind") == "product")
    listing = next(
        page_record
        for page_record in brief["site"]["pages"]
        if any(section.get("kind") == "products" and section.get("cart") for section in page_record.get("sections") or [])
    )
    _go(page, base, listing["route"], listing["id"])
    page.click(f'[data-product-link="{item["id"]}"]')
    page.wait_for_timeout(180)
    opened = page.query_selector(f'[data-product-detail="{item["id"]}"]') is not None
    on_route = item["route"].rstrip("/") in page.url.rstrip("/")
    report.add(
        "product cards open a detail page",
        PASSED if opened and on_route else FAILED,
        f"detail rendered: {opened}, route {item['route']!r}, url {page.url!r}",
    )
    page.click('[data-quantity="up"]')
    page.click(f'[data-add-id="{item["id"]}"]')
    page.wait_for_timeout(150)
    header_count = page.get_attribute("[data-bag-header-count]", "data-bag-header-count")
    status = page.query_selector(f'[data-added-status="{item["id"]}"]') is not None
    report.add(
        "product detail adds to the shared bag",
        PASSED if header_count == "2" and status else FAILED,
        f"header bag count {header_count!r}, confirmation shown: {status}",
    )
    related = page.query_selector_all("[data-related-id]")
    report.add(
        "product detail links to related pieces",
        PASSED if len(related) >= 2 else FAILED,
        f"{len(related)} related product card(s)",
    )


def check_articles(page, base, brief, report):
    target, section = _page_and_section(brief, "articles")
    if not target or not section:
        report.add("archive lists its own stories", SKIPPED, "this site has no editorial listing")
        return
    items = section["items"]
    if not items:
        report.add("archive lists its own stories", SKIPPED, "the featured section carries no list")
        return
    _go(page, base, target["route"], target["id"])
    results = lambda: int(page.get_attribute("[data-results-count]", "data-results-count") or 0)  # noqa: E731

    probe = items[0]["summary"].split()[0]
    expected = [
        item
        for item in items
        if matches(" ".join([item["title"], item["summary"], item["tag"], item["meta"]]), probe)
    ]
    page.fill('[data-search="articles"]', probe)
    page.wait_for_timeout(120)
    ok = results() == len(expected)
    report.add(
        "archive search filters its own stories",
        PASSED if ok else FAILED,
        f"query {probe!r}: expected {len(expected)}, page shows {results()}",
    )
    page.fill('[data-search="articles"]', "zzzz-no-story")
    page.wait_for_timeout(120)
    empty = page.query_selector("[data-empty-state='articles']") is not None
    report.add(
        "archive search explains an empty result",
        PASSED if empty and results() == 0 else FAILED,
        f"empty state present: {empty}, results: {results()}",
    )
    page.click("[data-empty-state='articles'] button")
    page.wait_for_timeout(120)

    if section.get("filters"):
        tag = section["filters"][0]
        expected_tag = [item for item in items if item["tag"] == tag]
        page.click(f'[data-tag="{tag}"]')
        page.wait_for_timeout(120)
        tags = page.eval_on_selector_all(
            "[data-article-id]", "nodes => nodes.map((n) => n.getAttribute('data-article-tag'))"
        )
        ok = results() == len(expected_tag) and set(tags) == {tag}
        report.add(
            "archive filter narrows to one subject",
            PASSED if ok else FAILED,
            f"subject {tag!r}: expected {len(expected_tag)}, page shows {results()} with subjects {sorted(set(tags))}",
        )
        page.click('[data-tag=""]')
        page.wait_for_timeout(120)

    first = items[0]
    page.click(f'[data-save-id="{first["id"]}"]')
    page.wait_for_timeout(120)
    saved = page.get_attribute("[data-saved-count]", "data-saved-count")
    listed = _text(page, "[data-saved-list]") if page.query_selector("[data-saved-list]") else ""
    report.add(
        "reading list saves a story",
        PASSED if saved == "1" and first["title"] in listed else FAILED,
        f"saved count {saved}, list text {listed[:80]!r}",
    )
    page.click(f'[data-save-id="{first["id"]}"]')
    page.wait_for_timeout(120)
    report.add(
        "reading list can be emptied",
        PASSED if page.get_attribute("[data-saved-count]", "data-saved-count") == "0" else FAILED,
        f"saved count after toggling off: {page.get_attribute('[data-saved-count]', 'data-saved-count')}",
    )


def check_modules(page, base, brief, report):
    target = _page_with(brief, "modules")
    if not target:
        return
    section = _section(target, "modules")
    items = section["items"]
    _go(page, base, target["route"], target["id"])
    probe = items[0]["name"].split("(")[0].split(".")[-1]
    expected = [item for item in items if matches(" ".join([item["name"], item["summary"], item["since"]]), probe)]
    page.fill('[data-search="modules"]', probe)
    page.wait_for_timeout(120)
    shown = int(page.get_attribute("[data-results-count]", "data-results-count") or 0)
    report.add(
        "reference search filters its own entries",
        PASSED if shown == len(expected) else FAILED,
        f"query {probe!r}: expected {len(expected)}, page shows {shown}",
    )


def check_faq(page, base, brief, report):
    target = _page_with(brief, "faq")
    if not target:
        return
    section = _section(target, "faq")
    _go(page, base, target["route"], target["id"])
    first = page.query_selector(".faq__item")
    if not first:
        report.add("questions expand", FAILED, "no disclosure widget rendered")
        return
    page.click(".faq__item summary")
    page.wait_for_timeout(120)
    opened = page.eval_on_selector(".faq__item", "node => node.open === true")
    answer = section["items"][0]["answer"]
    visible = answer[:30] in _text(page, ".faq__item")
    report.add(
        "questions expand",
        PASSED if opened and visible else FAILED,
        f"first question open: {opened}, answer text present: {visible}",
    )


def check_contact(page, base, brief, report):
    target = _page_with(brief, "contact")
    if not target:
        return
    section = _section(target, "contact")
    _go(page, base, target["route"], target["id"])
    page.click("[data-contact-submit]")
    page.wait_for_timeout(150)
    errors = page.eval_on_selector_all("[data-field-error]", "nodes => nodes.map((n) => n.textContent.trim())")
    success = page.query_selector('[data-form-status="sent"]') is not None
    required = [field for field in section["fields"] if field.get("required")]
    report.add(
        "contact form validates before sending",
        PASSED if len(errors) == len(required) and not success else FAILED,
        f"{len(errors)} field error(s) for {len(required)} required field(s); success shown: {success}",
    )
    page.fill('[data-contact-field="name"]', "Sam Rivers")
    page.fill('[data-contact-field="email"]', "not-an-email")
    page.fill('[data-contact-field="message"]', "A question long enough to pass the minimum length rule.")
    page.click("[data-contact-submit]")
    page.wait_for_timeout(150)
    email_error = page.query_selector('[data-field-error="email"]') is not None
    report.add(
        "contact form rejects a malformed email",
        PASSED if email_error else FAILED,
        f"email error shown: {email_error}",
    )
    page.fill('[data-contact-field="email"]', "sam@example.com")
    page.click("[data-contact-submit]")
    page.wait_for_timeout(150)
    sent = page.query_selector('[data-form-status="sent"]') is not None
    report.add(
        "contact form confirms a valid message",
        PASSED if sent else FAILED,
        "confirmation panel rendered after a valid submit" if sent else "no confirmation after a valid submit",
    )


def check_newsletter(page, base, brief, report):
    target = _page_with(brief, "newsletter")
    if not target:
        return
    _go(page, base, target["route"], target["id"])
    page.fill("[data-newsletter-email]", "nope")
    page.click("[data-newsletter-submit]")
    page.wait_for_timeout(150)
    error = page.query_selector('[data-newsletter-status="error"]') is not None
    report.add("newsletter rejects a bad address", PASSED if error else FAILED, f"error shown: {error}")
    page.fill("[data-newsletter-email]", "reader@example.com")
    page.click("[data-newsletter-submit]")
    page.wait_for_timeout(150)
    done = page.query_selector('[data-newsletter-status="done"]') is not None
    report.add("newsletter confirms a valid address", PASSED if done else FAILED, f"confirmation shown: {done}")


def check_mobile(page, base, brief, report, screenshots):
    home = brief["site"]["pages"][0]
    page.set_viewport_size(MOBILE)
    _go(page, base, home["route"], home["id"])
    # A full reload clears any bag/search state left by earlier checks, so the
    # mobile screenshot shows the site as a first-time visitor sees it.
    page.reload()
    page.wait_for_timeout(200)
    overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    report.add(
        "mobile layout has no horizontal overflow",
        PASSED if overflow <= 1 else FAILED,
        f"document width exceeds the 390px viewport by {overflow}px",
    )
    toggle_visible = page.is_visible("[data-menu-toggle]")
    report.add(
        "mobile menu control is visible",
        PASSED if toggle_visible else FAILED,
        f"menu toggle visible at 390px: {toggle_visible}",
    )
    nav_hidden = not page.is_visible(".site-nav__list")
    report.add(
        "mobile navigation is collapsed by default",
        PASSED if nav_hidden else FAILED,
        f"nav list visible before opening: {not nav_hidden}",
    )
    shot = _shot(page, screenshots, f"{home['id']}-mobile", full_page=False)
    if shot:
        report.screenshots.append(shot)
        for entry in report.pages:
            if entry["page_id"] == home["id"]:
                entry["mobile"] = shot
    page.click("[data-menu-toggle]")
    page.wait_for_timeout(150)
    expanded = page.get_attribute("[data-menu-toggle]", "aria-expanded")
    links_visible = page.is_visible(".site-nav__list .nav-link")
    _shot(page, screenshots, f"{home['id']}-mobile-menu", full_page=False)
    report.add(
        "mobile menu opens",
        PASSED if expanded == "true" and links_visible else FAILED,
        f"aria-expanded={expanded}, a nav link is visible: {links_visible}",
    )
    target = brief["site"]["nav"][1]
    page.click(f'a.nav-link[data-route="{target["route"]}"]')
    page.wait_for_timeout(250)
    page_id = next(entry["id"] for entry in brief["site"]["pages"] if entry["route"] == target["route"])
    arrived = page.query_selector(f'main[data-page-id="{page_id}"]') is not None
    closed = page.get_attribute("[data-menu-toggle]", "aria-expanded") == "false"
    report.add(
        "mobile menu navigates and closes",
        PASSED if arrived and closed else FAILED,
        f"arrived at {target['route']}: {arrived}, menu closed: {closed}",
    )
    page.set_viewport_size(DESKTOP)
    _go(page, base, home["route"], home["id"])
    report.add(
        "desktop navigation is inline",
        PASSED if page.is_visible(".site-nav__list") and not page.is_visible("[data-menu-toggle]") else FAILED,
        "nav list visible and the menu toggle hidden at 1280px",
    )


def check_tablet(page, base, brief, report, screenshots):
    home = brief["site"]["pages"][0]
    page.set_viewport_size(TABLET)
    _go(page, base, home["route"], home["id"])
    page.reload()
    page.wait_for_timeout(200)
    overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    report.add(
        "tablet layout has no horizontal overflow",
        PASSED if overflow <= 1 else FAILED,
        f"document width exceeds the 768px viewport by {overflow}px",
    )
    compact = page.is_visible("[data-menu-toggle]")
    report.add(
        "tablet navigation uses the compact menu",
        PASSED if compact else FAILED,
        f"menu toggle visible at 768px: {compact}",
    )
    shot = _shot(page, screenshots, f"{home['id']}-tablet", full_page=False)
    if shot:
        report.screenshots.append(shot)
    page.set_viewport_size(DESKTOP)


def check_identity(page, base, brief, reference_texts, report):
    home = brief["site"]["pages"][0]
    _go(page, base, home["route"], home["id"])
    brand = brief["brand"]["name"]
    header = _text(page, "header.site-header")
    title = page.title()
    report.add(
        "brand is rendered",
        PASSED if brand in header and brand in title else FAILED,
        f"brand {brand!r} in header: {brand in header}, in <title>: {brand in title}",
    )
    monogram = _text(page, ".brand__mark")
    report.add(
        "logo mark is the generated monogram",
        PASSED if monogram and monogram.strip() == brief["brand"]["monogram"] else FAILED,
        f"header mark reads {monogram.strip()!r}, brief says {brief['brand']['monogram']!r}",
    )
    accent = _hex_to_rgb((brief["design"]["palette"] or {}).get("accent"))
    applied = page.eval_on_selector(".brand__mark", "node => getComputedStyle(node).backgroundColor")
    report.add(
        "design tokens are the ones the brief derived",
        PASSED if accent and applied == _rgb_string(accent) else FAILED,
        f"brand mark background {applied!r}, brief accent {_rgb_string(accent)!r}",
    )
    reference_font = str(((brief["reference"]["design_language"] or {}).get("font_evidence") or [""])[0]).split(",")[0].strip(" \"'")
    body_font = page.eval_on_selector("body", "node => getComputedStyle(node).fontFamily")
    report.add(
        "body type is not the reference's font",
        PASSED if not reference_font or reference_font.lower() not in body_font.lower() else FAILED,
        f"body font {body_font!r} vs reference first family {reference_font!r}",
    )
    reference_accent = _hex_to_rgb(((brief["reference"]["design_language"] or {}).get("accent") or {}).get("value"))
    if accent and reference_accent:
        shift = round(abs(_hue(accent) - _hue(reference_accent)) % 360)
        shift = min(shift, 360 - shift)
        report.add(
            "accent hue is shifted from the reference",
            PASSED if shift >= 6 else FAILED,
            f"new accent {_rgb_string(accent)} is {shift}° from reference {_rgb_string(reference_accent)}",
        )
    else:
        report.add("accent hue is shifted from the reference", SKIPPED, "the reference declares no measurable accent")

    copied = []
    for entry in brief["site"]["pages"]:
        _go(page, base, entry["route"], entry["id"])
        visible = normalise(_text(page, "main") + " " + _text(page, "header.site-header"))
        for phrase in reference_texts:
            if phrase and normalise(phrase) in visible:
                copied.append((entry["route"], phrase[:60]))
    report.add(
        "no reference heading is reused as text",
        PASSED if reference_texts and not copied else FAILED,
        (f"{len(copied)} copied phrase(s): {copied[:3]}" if copied else f"; {len(reference_texts)} reference phrases checked")
        if reference_texts else "no reference phrase could be fingerprinted, so nothing was proven",
    )


def check_independence(page, base, brief, report, requests):
    source_host = urlparse((brief["reference"] or {}).get("url", "")).netloc.lower()
    iframes = page.evaluate("() => document.querySelectorAll('iframe').length")
    report.add("nothing embeds the reference", PASSED if iframes == 0 else FAILED, f"{iframes} iframe(s)")
    foreign = sorted(
        {
            urlparse(url).netloc.lower()
            for url in requests
            if url.startswith("http") and urlparse(url).netloc
            and urlparse(url).netloc.lower() != urlparse(base).netloc.lower()
        }
    )
    reached = [host for host in foreign if source_host and (host == source_host or host.endswith("." + source_host))]
    report.add(
        "no runtime request reaches the reference site",
        PASSED if not reached else FAILED,
        f"requested hosts: {foreign or ['none beyond the local server']}"
        + (f"; reference host reached: {reached}" if reached else ""),
    )
    attribution = page.query_selector("[data-inspired-by]")
    report.add(
        "inspiration is attributed as text",
        PASSED if attribution is not None else FAILED,
        f"footer attribution element present: {attribution is not None}",
    )


def reference_phrases(plan):
    """The reference's own distinctive strings, as copied-text fingerprints.

    Titles and headings are what a copier would reproduce first, so they are the
    fingerprint. Short generic headings ("Books", "Contact") are excluded: finding
    "Contact" on the new site would prove nothing.
    """
    phrases = []
    project = plan.get("project") or {}
    title = project.get("title")
    if isinstance(title, dict):
        title = title.get("value")
    if title and len(str(title)) >= 12:
        phrases.append(str(title))
    for page in plan.get("pages") or []:
        page_title = page.get("title")
        if isinstance(page_title, dict):
            page_title = page_title.get("value")
        if page_title and len(str(page_title)) >= 12:
            phrases.append(str(page_title))
        for section in page.get("sections") or []:
            heading = str(section.get("heading") or "").strip()
            heading = re.sub(r"^h[1-6]\s*:\s*", "", heading)
            if len(heading) >= 16:
                phrases.append(heading)
    unique = []
    for phrase in phrases:
        cleaned = " ".join(str(phrase).split())
        if cleaned and cleaned not in unique:
            unique.append(cleaned)
    unique.sort(key=len, reverse=True)
    return unique[:10]


def verify_project(project, plan=None, screenshots_dir=None, headless=True, use_build=True, log=lambda message: None):
    """Drive the generated site in Chromium and return the evidence."""
    from f19_browser.browser import browser_context

    brief = project.brief
    plan = plan or project.plan or {}
    source_host = urlparse((brief.get("reference") or {}).get("url", "")).netloc
    screenshots = Path(screenshots_dir) if screenshots_dir else None
    if screenshots:
        screenshots.mkdir(parents=True, exist_ok=True)

    server = serve_build if use_build else serve_frontend
    report = None
    with server(project, log=log) as base:
        report = VerificationReport(project=(brief.get("brand") or {}).get("name", ""), base_url=base)
        with browser_context(headless=headless, viewport=DESKTOP) as context:
            page = context.new_page()
            errors, requests = _console_collector(page)
            check_routes(page, base, brief, report, screenshots)
            check_layout(page, base, brief, report)
            check_products(page, base, brief, report)
            check_product_detail(page, base, brief, report)
            check_articles(page, base, brief, report)
            check_modules(page, base, brief, report)
            check_faq(page, base, brief, report)
            check_contact(page, base, brief, report)
            check_newsletter(page, base, brief, report)
            check_editorial(page, base, brief, report, screenshots)
            check_docs(page, base, brief, report)
            check_internal_links(page, base, brief, report)
            check_identity(page, base, brief, reference_phrases(plan), report)
            check_mobile(page, base, brief, report, screenshots)
            check_tablet(page, base, brief, report, screenshots)
            check_independence(page, base, brief, report, requests)
            reached = [url for url in requests if source_host and source_host in url]
            report.add(
                "no browser console errors",
                PASSED if not errors else FAILED,
                f"{len(errors)} error(s)" + (f": {errors[:3]}" if errors else "")
                + (f"; {len(reached)} request(s) to the reference host" if reached else ""),
            )
    return report


def load_brief(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def project_for(brief, root, plan=None):
    from website_inspired.generate import InspiredProject

    return InspiredProject(root=Path(root), brief=brief, plan=plan or {})


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m website_inspired.verify", description=__doc__.splitlines()[0])
    parser.add_argument("brief", help="path to website_brief.json")
    parser.add_argument("--project", required=True, help="generated project directory")
    parser.add_argument("--plan", default="", help="path to the reference website_plan.json (for fingerprinting)")
    parser.add_argument("--screenshots", default="", help="directory for one PNG per route, desktop and mobile")
    parser.add_argument("--dev", action="store_true", help="verify the dev server instead of the built dist")
    parser.add_argument("--headed", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):  # pragma: no cover
            pass

    brief = load_brief(args.brief)
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8")) if args.plan else {}
    project = project_for(brief, args.project, plan)
    try:
        report = verify_project(
            project,
            plan=plan,
            screenshots_dir=args.screenshots or None,
            headless=not args.headed,
            use_build=not args.dev,
            log=lambda message: print(message, file=sys.stderr),
        )
    except GenerationError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(report.to_markdown())
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
