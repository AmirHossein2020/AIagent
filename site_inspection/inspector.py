"""Inspect one page: fetch, render, measure, screenshot -- never invent.

Every method here degrades instead of raising. A page that times out, is blocked
by the guard, is not HTML, or fails SSL becomes a :class:`PageRecord` with an
``error`` and whatever could still be established about the request. That is what
keeps "one inaccessible page must not destroy the inspection" true in practice
rather than in prose.
"""

import re
import time
from pathlib import Path

from site_inspection.extract import build_page_record, extract_page
from site_inspection.model import PageRecord, evidence, fact
from site_inspection.transport import FetchFailed
from site_inspection.urls import UrlRejected

# Playwright's own error surface differs between versions; the guard has already
# recorded *why* a request was refused, so the message is secondary.
NAVIGATION_ERRORS = ("Error", "TimeoutError")


def _slug(text, limit=48):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", str(text or "")).strip("-")
    return (cleaned or "page")[:limit]


class InspectSession:
    """A browser context plus the rules for using it carefully."""

    def __init__(self, context, limits, guard, artifacts_dir, log=None):
        self.context = context
        self.limits = limits
        self.guard = guard
        self.artifacts = Path(artifacts_dir)
        self.log = log or (lambda message: None)

    # ------------------------------------------------------------------ public
    def inspect(self, item, deadline=None):
        """Inspect one crawl item and return a record, successful or not."""
        started = time.monotonic()
        self.artifacts.mkdir(parents=True, exist_ok=True)

        try:
            response = self.guard.prefetch(item.url)
        except UrlRejected as rejected:
            return self._failed(
                item, started, "blocked", f"{rejected.reason}: {rejected.detail}", status=0
            )
        except FetchFailed as failed:
            return self._failed(
                item, started, failed.reason, failed.detail, status=0
            )

        if not response.is_html:
            return self._failed(
                item,
                started,
                "non_html",
                f"content-type '{response.content_type or 'unknown'}' is not an HTML document",
                status=response.status,
                url=response.final_url,
            )

        console_errors = []
        failed_requests = []
        page = None
        try:
            page = self.context.new_page()
            page.set_default_timeout(self.limits.extraction_timeout_ms)
            page.on(
                "console",
                lambda message: console_errors.append(f"{message.type}: {message.text}"[:300])
                if message.type in ("error", "warning")
                else None,
            )
            page.on("pageerror", lambda error: console_errors.append(f"pageerror: {error}"[:300]))
            page.on(
                "requestfailed",
                lambda request: failed_requests.append(
                    f"{request.resource_type} {request.url}: {(request.failure or '')}"[:300]
                ),
            )

            budget_ms = self.limits.navigation_timeout_ms
            if deadline is not None:
                remaining = int((deadline - time.monotonic()) * 1000)
                if remaining <= 0:
                    return self._failed(item, started, "deadline", "inspection deadline reached")
                budget_ms = max(1000, min(budget_ms, remaining))

            # The document is already in the guard's cache, so this navigation
            # performs no network request: the bytes are served to the browser.
            page.goto(response.final_url, wait_until="domcontentloaded", timeout=budget_ms)
            try:
                page.wait_for_load_state("networkidle", timeout=self.limits.settle_timeout_ms)
            except Exception:  # noqa: BLE001 - pages that never go idle are normal
                pass

            extraction = extract_page(page, timeout_ms=self.limits.extraction_timeout_ms)
            responsive = [
                {
                    "viewport": list(self.limits.viewport),
                    "scroll_width": extraction.get("page", {}).get("scroll", {}).get("width", 0),
                    "client_width": extraction.get("page", {}).get("scroll", {}).get("client_width", 0),
                    "overflow": (
                        extraction.get("page", {}).get("scroll", {}).get("width", 0)
                        > extraction.get("page", {}).get("scroll", {}).get("client_width", 0)
                    ),
                    "basis": "observed",
                }
            ]
            if self.limits.measure_mobile:
                mobile = self._measure_mobile(page)
                if mobile:
                    responsive.append(mobile)

            screenshot = ""
            if self.limits.capture_screenshots:
                screenshot = self._screenshot(page, item.url, item.depth)

            record = build_page_record(
                extraction,
                requested_url=item.url,
                discovered_on=item.discovered_on,
                final_url=response.final_url,
                status=response.status,
                depth=item.depth,
                elapsed_seconds=time.monotonic() - started,
                screenshot=screenshot,
                content_type=response.content_type,
                body_bytes=len(response.body),
                redirects=response.redirects,
                console_errors=console_errors,
                failed_requests=failed_requests,
            )
            record.responsive = responsive
            return record
        except Exception as error:  # noqa: BLE001 - a page must never abort the run
            reason = "navigation_failed"
            if type(error).__name__ in ("TimeoutError",):
                reason = "timeout"
            detail = f"{type(error).__name__}: {str(error)[:300]}"
            record = self._failed(
                item,
                started,
                reason,
                detail,
                status=response.status,
                url=response.final_url,
                discovered_on=item.discovered_on,
                console_errors=console_errors,
                failed_requests=failed_requests,
            )
            return record
        finally:
            if page is not None:
                try:
                    page.close()
                except Exception:  # noqa: BLE001
                    pass

    # ---------------------------------------------------------------- helpers
    def _measure_mobile(self, page):
        width, height = self.limits.mobile_viewport
        try:
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(250)
            measured = page.evaluate(
                """() => ({
                    scroll: document.documentElement.scrollWidth,
                    client: document.documentElement.clientWidth,
                    hidden_links: [...document.querySelectorAll('a[href]')].filter(el => {
                        const r = el.getBoundingClientRect();
                        return r.width === 0 || r.height === 0;
                    }).length,
                    hidden_nav: [...document.querySelectorAll('nav')].filter(el => {
                        const r = el.getBoundingClientRect();
                        return r.width === 0 || r.height === 0;
                    }).length
                })"""
            )
            return {
                "viewport": [width, height],
                "scroll_width": measured.get("scroll", 0),
                "client_width": measured.get("client", 0),
                "overflow": measured.get("scroll", 0) > measured.get("client", 0),
                "hidden_links": measured.get("hidden_links", 0),
                "hidden_nav": measured.get("hidden_nav", 0),
                "basis": "observed",
            }
        except Exception as error:  # noqa: BLE001
            return {"viewport": [width, height], "error": f"{type(error).__name__}: {error}"[:200]}
        finally:
            try:
                page.set_viewport_size(
                    {"width": self.limits.viewport[0], "height": self.limits.viewport[1]}
                )
            except Exception:  # noqa: BLE001
                pass

    def _screenshot(self, page, url, depth):
        name = f"{_slug(url.split('//')[-1], 40)}-d{depth}.png"
        target = self.artifacts / name
        try:
            page.screenshot(path=str(target), full_page=False)
            return target.as_posix()
        except Exception as error:  # noqa: BLE001
            self.log(f"screenshot failed for {url}: {error}")
            return ""

    def _failed(
        self,
        item,
        started,
        reason,
        detail,
        status=0,
        url="",
        discovered_on="",
        console_errors=(),
        failed_requests=(),
    ):
        final_url = url or item.url
        return PageRecord(
            requested_url=item.url,
            url=final_url,
            status=status,
            depth=item.depth,
            discovered_on=discovered_on or item.discovered_on,
            elapsed_seconds=round(time.monotonic() - started, 2),
            identity={
                "requested_url": fact(item.url, evidence=[evidence("page", item.url)]),
                "final_url": fact(final_url, evidence=[evidence("page", final_url)]),
                "status": fact(status, evidence=[evidence("page", final_url, excerpt=reason)]),
            },
            structure={},
            unavailable=[{"field": "page", "reason": reason, "detail": detail}],
            console_errors=list(console_errors),
            failed_requests=list(failed_requests),
            error=f"{reason}: {detail}",
        )
