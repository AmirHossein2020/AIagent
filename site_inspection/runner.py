"""One inspection, from URL to structured observations.

The order matters and is deliberate:

1. validate the URL, resolve it, refuse internal addresses;
2. fetch the landing document *ourselves* so its redirect chain is validated hop
   by hop and no second resolution can be won by a rebinding host;
3. anchor the crawl to the origin that document finally answered from;
4. read robots.txt through the same guarded transport;
5. only then start a browser, with the document cache pre-seeded so the landing
   page is not requested twice;
6. crawl breadth-first, recording every refusal.
"""

import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from f19_browser.browser import browser_context

from site_inspection.extract import internal_links
from site_inspection.frontier import Frontier
from site_inspection.guard import BrowserGuard
from site_inspection.inspector import InspectSession
from site_inspection.limits import InspectionLimits
from site_inspection.model import InspectionResult
from site_inspection.robots import RobotsCache
from site_inspection.transport import DocumentFetcher, FetchFailed
from site_inspection.urls import Resolver, UrlGuard, UrlRejected, origin_of


def _timestamp():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _slug(text, limit=48):
    cleaned = "".join(char if char.isalnum() or char in ".-" else "-" for char in str(text or ""))
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return (cleaned.strip("-") or "site")[:limit]


def inspect_site(url, limits=None, artifacts_dir=None, log=None, should_stop=None):
    """Inspect a public site and return an :class:`InspectionResult`.

    Never raises for a site problem: an unusable URL, an unreachable host, a
    robots denial or a failed browser start all come back as a result whose
    ``errors`` explain what happened and whose ``pages`` may still be partial.
    """
    limits, notes = (limits or InspectionLimits()).validated()
    say = log or (lambda message: None)
    started_at = _timestamp()
    clock = time.monotonic()
    deadline = clock + limits.deadline_seconds

    result = InspectionResult(
        requested_url=str(url or ""),
        started_at=started_at,
        limits=limits.to_dict(),
        notes=list(notes),
    )

    url_guard = UrlGuard(
        policy=limits.address_policy,
        resolver=Resolver(ttl_seconds=15.0),
        max_url_length=limits.max_url_length,
    )
    entry_verdict = url_guard.check(url, kind="document")
    if not entry_verdict.allowed:
        result.errors.append(
            {
                "stage": "url",
                "reason": entry_verdict.reason,
                "detail": entry_verdict.detail,
                "url": entry_verdict.url or str(url or ""),
            }
        )
        result.finished_at = _timestamp()
        result.duration_seconds = time.monotonic() - clock
        result.rebinds = list(url_guard.rebinds)
        return result

    fetcher = DocumentFetcher(url_guard, limits, log=say)

    # The landing document is fetched here, before a browser exists, so its
    # redirect chain cannot take the browser somewhere we never approved.
    try:
        landing = fetcher.fetch(entry_verdict.url)
    except UrlRejected as rejected:
        result.errors.append(
            {"stage": "landing", "reason": rejected.reason, "detail": rejected.detail,
             "url": rejected.url}
        )
        result.blocked_requests = []
        result.finished_at = _timestamp()
        result.duration_seconds = time.monotonic() - clock
        result.rebinds = list(url_guard.rebinds)
        return result
    except FetchFailed as failed:
        result.errors.append(
            {"stage": "landing", "reason": failed.reason, "detail": failed.detail, "url": failed.url}
        )
        result.finished_at = _timestamp()
        result.duration_seconds = time.monotonic() - clock
        result.rebinds = list(url_guard.rebinds)
        return result

    if not landing.is_html:
        result.errors.append(
            {
                "stage": "landing",
                "reason": "non_html",
                "detail": f"content-type '{landing.content_type or 'unknown'}' is not HTML",
                "url": landing.final_url,
            }
        )
        result.finished_at = _timestamp()
        result.duration_seconds = time.monotonic() - clock
        return result

    result.entry_url = landing.final_url
    result.origin = origin_of(landing.final_url)
    if landing.redirects:
        result.notes.append(
            "landing document redirected: "
            + " -> ".join(hop["to"] for hop in landing.redirects)
        )

    robots = RobotsCache(fetcher, limits, log=say).policy_for(result.origin)
    result.robots = robots.to_dict()
    if not robots.allows(landing.final_url):
        result.errors.append(
            {
                "stage": "robots",
                "reason": "robots",
                "detail": "robots.txt disallows the landing document for our user agent",
                "url": landing.final_url,
            }
        )
        result.finished_at = _timestamp()
        result.duration_seconds = time.monotonic() - clock
        return result
    if robots.error:
        result.notes.append(f"robots.txt: {robots.error}")

    frontier = Frontier(result.origin, limits, robots=robots, log=say)
    frontier.push(landing.final_url, depth=0, discovered_on="")

    artifacts = Path(artifacts_dir) if artifacts_dir else Path("site_inspection_artifacts") / _slug(
        result.origin.split("//")[-1]
    )
    artifacts.mkdir(parents=True, exist_ok=True)

    delay = max(limits.politeness_delay_seconds, robots.crawl_delay or 0.0)

    try:
        with browser_context(
            headless=limits.headless,
            viewport={"width": limits.viewport[0], "height": limits.viewport[1]},
        ) as context:
            guard = BrowserGuard(url_guard, limits, fetcher, log=say)
            guard.install(context)
            # Pre-seeded so the landing document is rendered from the bytes we
            # already fetched and validated, not fetched a second time.
            guard.documents[landing.final_url] = landing
            guard.documents.setdefault(landing.requested_url, landing)
            session = InspectSession(context, limits, guard, artifacts, log=say)

            while True:
                if should_stop is not None and should_stop():
                    result.limits_hit.append("cancelled")
                    result.notes.append("inspection cancelled by caller")
                    break
                if time.monotonic() >= deadline:
                    result.limits_hit.append("deadline")
                    say("deadline reached; stopping crawl")
                    break
                item = frontier.pop()
                if item is None:
                    break
                say(f"inspecting depth {item.depth}: {item.url}")
                record = session.inspect(item, deadline=deadline)
                result.pages.append(record)
                if not record.ok:
                    say(f"  failed [{record.error[:90]}]")
                    continue
                self_links = 0
                for link in internal_links(record):
                    if link["rel"] and "nofollow" in link["rel"].lower():
                        # The site asked us not to follow it; recording the
                        # refusal keeps the crawl log honest.
                        frontier.refuse(
                            link["url"],
                            "nofollow",
                            "the anchor declares rel=nofollow",
                            depth=item.depth + 1,
                            discovered_on=record.url,
                        )
                        continue
                    frontier.push(link["url"], depth=item.depth + 1, discovered_on=record.url)
                    self_links += 1
                say(f"  {record.links.get('total', 0)} links, {self_links} offered to the frontier")
                if frontier.pending and time.monotonic() < deadline:
                    time.sleep(delay)

            result.blocked_requests = list(guard.blocked)
            result.errors.extend(guard.fetch_failures)
            result.notes.extend(
                f"in-page redirect: {note['requested_url']} -> {note['final_url']} (rendered under the requested URL)"
                for note in guard.document_notes
            )
            if guard.proxy_fallback:
                result.notes.append(
                    "route.fetch(max_redirects=0) is unavailable in this Playwright; "
                    "subresource redirects were blocked instead of followed"
                )
    except Exception as error:  # noqa: BLE001 - browser startup and teardown are external
        result.errors.append(
            {
                "stage": "browser",
                "reason": "browser_unavailable",
                "detail": f"{type(error).__name__}: {error}"[:400],
                "url": result.entry_url,
            }
        )

    result.skipped = frontier.offers()
    result.limits_hit = list(dict.fromkeys(list(frontier.limits_hit) + list(result.limits_hit)))
    result.rebinds = list(url_guard.rebinds)
    result.finished_at = _timestamp()
    result.duration_seconds = time.monotonic() - clock
    if not result.pages and not result.errors:
        result.errors.append(
            {
                "stage": "crawl",
                "reason": "nothing_inspected",
                "detail": "the crawl produced no pages; check the skipped list for the reason",
                "url": result.entry_url,
            }
        )
    return result


def stop_event():
    """A ``should_stop`` callable backed by ``threading.Event`` (for GUIs/tests)."""
    event = threading.Event()
    return event, event.is_set
