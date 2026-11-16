"""Enforce the address policy inside the browser, request by request.

The measured behaviour that shaped this file: with ``context.route("**/*")``
installed, Playwright intercepts subresources but *not* document redirect hops --
the browser followed a ``302`` to an internal address and that server received the
request. Consequences:

* documents are never fetched by the browser at all; this guard fetches them with
  :class:`~site_inspection.transport.DocumentFetcher` (validated address, manual
  redirect loop) and hands the bytes back with ``route.fulfill``;
* subresources are proxied with ``route.fetch(max_redirects=0)`` so every redirect
  destination is validated before the browser is allowed to follow it;
* any request that cannot be validated is aborted, never continued: "if safe
  enforcement cannot be guaranteed for a request, block it".
"""

import time

from site_inspection.model import BlockedRecord
from site_inspection.transport import REDIRECT_STATUSES, FetchFailed
from site_inspection.urls import UrlRejected, canonicalize

# Requests that are not network destinations at all.
INLINE_SCHEMES = ("data:", "blob:", "about:")


class BrowserGuard:
    """A route handler plus the record of everything it refused."""

    def __init__(self, url_guard, limits, fetcher, log=None):
        self.url_guard = url_guard
        self.limits = limits
        self.fetcher = fetcher
        self.log = log or (lambda message: None)
        self.blocked = []
        self.fetch_failures = []
        self.documents = {}
        self.document_notes = []
        self.subresources_allowed = 0
        self.subresources_blocked = 0
        self.proxy_fallback = False
        self._supported = {}

    # ------------------------------------------------------------------ setup
    def install(self, context):
        context.route("**/*", self.handle)

    def prefetch(self, url):
        """Fetch and validate a document before the browser is pointed at it.

        Doing this first means redirects are resolved with correct URL semantics
        (the browser navigates to the *final* URL, so relative links resolve
        against the right base) and each document is requested exactly once.
        A document already in the cache is returned without a second request.
        """
        try:
            cached = self.documents.get(canonicalize(url, max_length=self.limits.max_url_length))
        except UrlRejected:
            cached = None
        if cached is not None:
            return cached
        response = self.fetcher.fetch(url)
        self.documents[response.final_url] = response
        self.documents.setdefault(response.requested_url, response)
        return response

    # ---------------------------------------------------------------- routing
    def handle(self, route):
        request = route.request
        url = request.url
        resource_type = request.resource_type or "other"

        if url.startswith(INLINE_SCHEMES):
            route.continue_()
            return

        is_document = resource_type == "document"
        verdict = self.url_guard.check(url, kind="document" if is_document else "subresource")
        if not verdict.allowed:
            self._block(url, verdict.reason, verdict.detail, resource_type, is_document)
            self._abort(route)
            return

        if is_document:
            self._fulfill_document(route, verdict)
        else:
            self._proxy_subresource(route, verdict, resource_type)

    # --------------------------------------------------------------- documents
    def _fulfill_document(self, route, verdict):
        cached = self.documents.get(verdict.url)
        if cached is not None:
            self._fulfill(route, cached)
            return
        try:
            response = self.fetcher.fetch(verdict.url)
        except UrlRejected as rejected:
            self._block(
                verdict.url, rejected.reason, rejected.detail, "document", True
            )
            self._abort(route)
            return
        except FetchFailed as failed:
            self._fail(verdict.url, failed)
            self._abort(route)
            return
        self.documents[response.final_url] = response
        if response.final_url != verdict.url:
            # A redirect inside an in-page navigation. The bytes are correct but
            # the browser keeps the requested URL as its base.
            self.document_notes.append(
                {
                    "requested_url": verdict.url,
                    "final_url": response.final_url,
                    "note": "in-page navigation was redirected; rendered under the requested URL",
                }
            )
        self._fulfill(route, response)

    def _fulfill(self, route, response):
        try:
            route.fulfill(
                status=response.status,
                headers=response.fulfill_headers(),
                body=response.body,
            )
        except Exception as error:  # noqa: BLE001 - a broken route must not kill the run
            self.log(f"could not fulfill {response.final_url}: {error}")
            self._abort(route)

    # ------------------------------------------------------------ subresources
    def _proxy_subresource(self, route, verdict, resource_type):
        if not self.limits.intercept_subresources:
            self.subresources_allowed += 1
            route.continue_()
            return

        url = verdict.url
        started = time.monotonic()
        try:
            response = self._fetch_without_redirects(route, url)
        except UrlRejected as rejected:
            self._block(url, rejected.reason, rejected.detail, resource_type, False)
            self._abort(route)
            return
        except FetchFailed as failed:
            self._fail(url, failed)
            self._abort(route)
            return
        except Exception as error:  # noqa: BLE001 - network-level failure
            self._fail(url, FetchFailed("request_failed", f"{type(error).__name__}: {error}", url))
            self._abort(route)
            return

        hops = 0
        while response.status in REDIRECT_STATUSES and hops < self.limits.max_redirects:
            location = (response.headers or {}).get("location")
            if not location:
                break
            try:
                target = canonicalize(
                    location,
                    base=response.url or url,
                    max_length=self.limits.max_url_length,
                )
            except UrlRejected as rejected:
                self._block(url, "redirect_target", rejected.detail, resource_type, False)
                self._abort(route)
                return
            hop_verdict = self.url_guard.check(target, kind="subresource")
            if not hop_verdict.allowed:
                self._block(
                    target,
                    hop_verdict.reason,
                    f"redirect from {url} refused: {hop_verdict.detail}",
                    resource_type,
                    False,
                )
                self._abort(route)
                return
            try:
                response = self._fetch_without_redirects(route, target)
            except Exception as error:  # noqa: BLE001
                self._fail(target, FetchFailed("request_failed", str(error), target))
                self._abort(route)
                return
            hops += 1

        try:
            route.fulfill(response=response)
            self.subresources_allowed += 1
        except Exception as error:  # noqa: BLE001
            self._fail(url, FetchFailed("fulfill_failed", str(error), url))
            self._abort(route)
        self.log(f"proxied {resource_type} {url} in {time.monotonic() - started:.3f}s")

    def _fetch_without_redirects(self, route, url):
        """``route.fetch`` with redirect following disabled.

        If the installed Playwright does not support ``max_redirects`` we abort
        rather than silently letting the browser follow an unvalidated redirect.
        """
        if self._supported.get("max_redirects") is False:
            raise UrlRejected(url, "unsupported", "route.fetch(max_redirects=0) is unavailable")
        try:
            return route.fetch(max_redirects=0)
        except TypeError as error:
            self._supported["max_redirects"] = False
            self.proxy_fallback = True
            self.log(f"route.fetch has no max_redirects support: {error}")
            raise UrlRejected(
                url, "unsupported", "route.fetch(max_redirects=0) is unavailable"
            ) from error

    # ----------------------------------------------------------------- records
    def _block(self, url, reason, detail, resource_type, is_document):
        self.blocked.append(
            BlockedRecord(
                url=url,
                reason=reason,
                detail=detail,
                resource_type=resource_type,
                phase="document" if is_document else "subresource",
            )
        )
        if not is_document:
            self.subresources_blocked += 1
        self.log(f"blocked [{reason}] {url}")

    def _fail(self, url, failed):
        # Playwright error messages can contain a multi-line header dump; the
        # record keeps a flattened excerpt so logs and JSON stay readable.
        detail = " | ".join(str(failed.detail).split())[:300]
        self.fetch_failures.append(
            {"url": failed.url or url, "reason": failed.reason, "detail": detail}
        )
        self.log(f"fetch failed [{failed.reason}] {url}: {detail[:120]}")

    @staticmethod
    def _abort(route):
        try:
            route.abort("blockedbyclient")
        except Exception:  # noqa: BLE001 - already handled by the browser
            pass
