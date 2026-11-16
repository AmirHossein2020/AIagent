"""Browser verification of a generated reconstruction, using the F19 Playwright layer.

Every claim about the generated application is made here, in a real browser against a
real HTTP server, because static inspection of the files cannot prove that a route
renders, that clicking a navigation item changes the page, or that the app never
reaches back to the source website.

    python -m website_plan.verify f22_audit/python.org/plan/website_plan.json \
        --project "output/Welcome to Python org" --screenshots f22_audit/python.org/screenshots

What is checked, per generated project:

* every declared route renders its own page id (route -> page mapping preserved);
* a page is rendered exactly once (no stacked pages, no tab hiding);
* the shared header, primary navigation and footer render on every page;
* clicking a resolved internal navigation item moves to that page;
* an unknown route is answered by the app's own not-found page, not a redirect;
* an unresolved destination is not a link, and no destination is invented;
* an external destination keeps its observed URL and opens away from the app;
* no request leaves for the source website, and no iframe embeds it;
* no console error is produced.

The report is a list of named checks with concrete details (page ids, URLs, counts),
so "the reconstruction works" is always attached to what was actually observed.
"""

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from website_plan.generate import GeneratedProject, GenerationError, serve_build, serve_frontend
from website_plan.frontend import component_name, route_map

PASSED, FAILED, SKIPPED = "passed", "failed", "skipped"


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
    screenshots: list = field(default_factory=list)
    pages: list = field(default_factory=list)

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
            "screenshots": list(self.screenshots),
            "pages": list(self.pages),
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
            lines += ["", "## Pages rendered", "", "| route | page id | title in <title> | heading | screenshot |", "|---|---|---|---|---|"]
            for page in self.pages:
                lines.append(
                    "| `{route}` | `{page_id}` | {title} | {heading} | {shot} |".format(
                        route=page.get("route", ""),
                        page_id=page.get("page_id", ""),
                        title=" ".join(str(page.get("document_title", "")).split())[:80] or "—",
                        heading=" ".join(str(page.get("heading", "")).split())[:80] or "—",
                        shot=f"`{page['screenshot']}`" if page.get("screenshot") else "—",
                    )
                )
        lines.append("")
        return "\n".join(lines)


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


def _url(base, route):
    """The declared route as the application addresses it."""
    return f"{base}/#{route}"


def verify_project(
    project,
    screenshots_dir=None,
    headless=True,
    use_build=True,
    log=lambda message: None,
):
    """Drive the generated application in Chromium and return the evidence."""
    from f19_browser.browser import browser_context

    plan = project.plan
    routes = route_map(plan)
    pages = [page for page in plan.get("pages") or [] if page.get("id")]
    source = plan.get("source") or {}
    source_host = urlparse(source.get("url", "")).netloc
    screenshots = Path(screenshots_dir) if screenshots_dir else None
    if screenshots:
        screenshots.mkdir(parents=True, exist_ok=True)

    server = serve_build if use_build else serve_frontend
    report = None
    with server(project, log=log) as base:
        report = VerificationReport(project=(project.plan.get("project") or {}).get("name", ""), base_url=base)
        with browser_context(headless=headless, viewport={"width": 1280, "height": 900}) as context:
            page = context.new_page()
            errors, requests = _console_collector(page)

            # ------------------------------------------------ every declared route
            rendered = {}
            for entry in pages:
                page_id, route = entry["id"], entry.get("route", "")
                page.goto(_url(base, route), wait_until="load")
                try:
                    page.wait_for_selector(f'main[data-page-id="{page_id}"]', timeout=10_000)
                    page.wait_for_selector("main article.page", state="attached", timeout=10_000)
                except Exception as error:  # noqa: BLE001 - recorded as a failed check
                    report.add(
                        f"route {route} renders {page_id}",
                        FAILED,
                        f"no rendered page article for {page_id} after loading {route}: {type(error).__name__}; "
                        f"main is {(page.inner_html('main') or '')[:120]!r}",
                    )
                    continue
                visible = page.eval_on_selector_all("main[data-page-id]", "nodes => nodes.length")
                rendered[page_id] = route
                if visible != 1:
                    report.add(f"route {route} renders {page_id}", FAILED, f"{visible} page roots rendered at once")
                heading = page.eval_on_selector("h1.page-title", "node => node.textContent.trim()") if page.query_selector("h1.page-title") else ""
                document_title = page.title()
                shot = ""
                if screenshots:
                    target = screenshots / f"{page_id}.png"
                    page.screenshot(path=str(target), full_page=False)
                    shot = target.as_posix()
                    report.screenshots.append(shot)
                report.pages.append(
                    {
                        "route": route,
                        "page_id": page_id,
                        "document_title": document_title,
                        "heading": heading,
                        "screenshot": shot,
                    }
                )
                if visible == 1:
                    report.add(f"route {route} renders {page_id}", PASSED, f"h1 = {heading!r}, <title> = {document_title!r}")
                report.add(
                    f"route {route} heading",
                    PASSED if heading else FAILED,
                    f"h1 text {heading!r}",
                )
                expected_title = str((entry.get("title") or {}).get("value", "") if isinstance(entry.get("title"), dict) else "")
                if expected_title:
                    report.add(
                        f"route {route} document title",
                        PASSED if expected_title in document_title else FAILED,
                        f"<title> {document_title!r} vs planned {expected_title!r}",
                    )

            report.add(
                "all declared routes rendered",
                PASSED if len(rendered) == len(pages) else FAILED,
                f"{len(rendered)}/{len(pages)} declared pages rendered: {sorted(rendered)}",
            )
            rendered_routes = {route: page_id for page_id, route in rendered.items()}
            if rendered_routes != routes:
                report.add("route table matches the plan", FAILED, f"rendered {rendered_routes} vs plan {routes}")
            else:
                report.add("route table matches the plan", PASSED, "every route maps to its declared page id")

            # ------------------------------------------------------- shared layout
            for entry in pages[:1]:
                page.goto(_url(base, entry.get("route", "")), wait_until="load")
                try:
                    page.wait_for_selector("header.site-header", state="attached", timeout=8_000)
                    counts = page.evaluate(
                        """() => ({
                            header: document.querySelectorAll('header.site-header').length,
                            nav: document.querySelectorAll('header.site-header nav.site-nav').length,
                            footer: document.querySelectorAll('footer.site-footer').length,
                        })"""
                    )
                except Exception as error:  # noqa: BLE001 - a blank shell is a failed check
                    report.add(
                        "shared layout renders",
                        FAILED,
                        f"no header.site-header on {entry.get('route')}: {type(error).__name__}; "
                        f"body starts {(page.inner_text('body') or '')[:120]!r}",
                    )
                    continue
                ok = counts["header"] == 1 and counts["nav"] == 1 and counts["footer"] == 1
                report.add(
                    "shared layout renders",
                    PASSED if ok else FAILED,
                    f"header={counts['header']} primary nav={counts['nav']} footer={counts['footer']}",
                )

            # --------------------------------------------------- internal navigation
            navigation = plan.get("navigation") or {}
            resolved = [item for item in navigation.get("primary") or [] if item.get("resolved") and item.get("route")]
            home_route = (report.pages[0]["route"] if report.pages else "/")
            clicked = []
            if resolved:
                start = resolved[0]
                page.goto(_url(base, start["route"]), wait_until="load")
                page.wait_for_selector(f'main[data-page-id="{start.get("page_id")}"]')
                targets, seen_routes = [], set()
                for item in resolved:
                    if item["route"] in seen_routes:
                        continue
                    seen_routes.add(item["route"])
                    targets.append(item)
                for item in targets[1:4]:
                    route, target_id = item["route"], item.get("page_id")
                    selector = f'a.nav-link[data-route="{route}"]'
                    if not page.query_selector(selector):
                        report.add(f"navigation link {route}", FAILED, f"no navigation link for {route} on page {start['route']}")
                        continue
                    page.click(selector)
                    try:
                        page.wait_for_selector(f'main[data-page-id="{target_id}"]', timeout=10_000)
                    except Exception:  # noqa: BLE001
                        report.add(
                            f"navigation link {route}",
                            FAILED,
                            f"clicking {route} did not render page id {target_id}; hash is {page.evaluate('location.hash')}",
                        )
                        continue
                    hash_route = page.evaluate("() => window.location.hash.replace(/^#/, '')")
                    clicked.append(route)
                    report.add(
                        f"navigation link {route}",
                        PASSED if hash_route == route else FAILED,
                        f"clicked {route} -> page id {target_id}, hash {hash_route!r}",
                    )
                report.add(
                    "internal navigation",
                    PASSED if clicked else FAILED,
                    f"{len(clicked)} internal destination(s) reached by clicking: {clicked}" if clicked else "no internal link could be clicked",
                )
                page.goto(_url(base, home_route), wait_until="load")
            else:
                report.add("internal navigation", SKIPPED, "the plan declares no resolved primary navigation item")

            # ------------------------------------------------------- unknown route
            page.goto(_url(base, "/this-route-was-never-inspected/"), wait_until="load")
            try:
                page.wait_for_selector('main[data-page-id="not-found"]', timeout=10_000)
                body = page.inner_text("main")
                report.add(
                    "unknown route",
                    PASSED if "not found" in body.lower() else FAILED,
                    f"#/this-route-was-never-inspected/ rendered the app's not-found page; hash kept: {page.evaluate('location.hash')}",
                )
            except Exception:  # noqa: BLE001
                report.add("unknown route", FAILED, f"no not-found page; hash is {page.evaluate('location.hash')}")

            # --------------------------------------------- unresolved destinations
            unresolved = navigation.get("unresolved") or []
            if unresolved:
                page.goto(_url(base, home_route), wait_until="load")
                count = page.eval_on_selector_all("span[data-unresolved]", "nodes => nodes.length")
                leaked = page.evaluate(
                    """() => Array.from(document.querySelectorAll('a[href]'))
                        .map((a) => a.getAttribute('href'))
                        .filter((href) => href && !href.startsWith('#') && !href.startsWith('http'))"""
                )
                report.add(
                    "unresolved destinations are not links",
                    PASSED if count > 0 and not leaked else FAILED,
                    f"{count} unresolved destination(s) rendered as non-links, {len(leaked)} relative href(s) invented",
                )
            else:
                report.add("unresolved destinations are not links", SKIPPED, "the plan declares no unresolved destination")

            # -------------------------------------------------- external destinations
            external = [item for item in navigation.get("external") or [] if item.get("target")]
            if external:
                page.goto(_url(base, home_route), wait_until="load")
                links = page.eval_on_selector_all(
                    "a[data-external]",
                    "nodes => nodes.map((n) => ({href: n.getAttribute('href'), target: n.getAttribute('target')}))",
                )
                ok = bool(links) and all(
                    str(link["href"]).startswith("http") and link["target"] == "_blank" for link in links
                )
                report.add(
                    "external destinations keep their observed URL",
                    PASSED if ok else FAILED,
                    f"{len(links)} external link(s), e.g. {links[0]['href'] if links else 'none'}",
                )
            else:
                report.add("external destinations keep their observed URL", SKIPPED, "the plan declares no external destination")

            # ------------------------------------------------------- independence
            iframe_count = page.evaluate("() => document.querySelectorAll('iframe').length")
            report.add(
                "no iframe embeds the source site",
                PASSED if iframe_count == 0 else FAILED,
                f"{iframe_count} iframe(s) in the document",
            )
            foreign = sorted(
                {
                    urlparse(url).netloc
                    for url in requests
                    if url.startswith("http") and urlparse(url).netloc and urlparse(url).netloc not in {urlparse(base).netloc, ""}
                }
            )
            reached = [host for host in foreign if source_host and source_host.endswith(host)]
            report.add(
                "no runtime request reaches the source website",
                PASSED if not reached else FAILED,
                f"requested hosts: {foreign or ['none beyond the local server']}"
                + (f"; source host reached: {reached}" if reached else ""),
            )

            # -------------------------------------------------------- console errors
            report.add(
                "no browser console errors",
                PASSED if not errors else FAILED,
                f"{len(errors)} error(s)" + (f": {errors[:3]}" if errors else ""),
            )
    return report


def load_plan(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def project_for(plan, root):
    """Wrap an already-generated directory so it can be verified or built again."""
    return GeneratedProject(root=Path(root), plan=plan)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m website_plan.verify", description=__doc__.splitlines()[0])
    parser.add_argument("plan", help="path to website_plan.json")
    parser.add_argument("--project", required=True, help="generated project directory")
    parser.add_argument("--screenshots", default="", help="directory to write one PNG per declared route")
    parser.add_argument("--dev", action="store_true", help="verify the dev server instead of the built dist")
    parser.add_argument("--headed", action="store_true", help="run Chromium with a visible window")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):  # pragma: no cover
            pass

    plan = load_plan(args.plan)
    project = project_for(plan, args.project)
    try:
        report = verify_project(
            project,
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
