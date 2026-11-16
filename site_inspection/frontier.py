"""The crawl frontier: what to visit next, and why everything else was refused.

Every refusal is recorded with a machine-readable reason, because "we only looked
at four pages" is a fact the report has to be able to explain.

Identity rules worth stating explicitly:

* the fragment is dropped, so ``/page#top`` and ``/page#bottom`` are one page and
  a fragment-only link can never become a second crawled page;
* a trailing slash is preserved, so ``/about`` and ``/about/`` stay distinct --
  servers may answer them differently and merging them would be wrong;
* a query string is part of identity, so ``/search?q=a`` and ``/search?q=b`` are
  two pages (they may well be the same template, which the analyst can see later
  from the extraction, but the crawler must not assume it);
* file-like links (images, PDFs, archives, stylesheets) are not crawl targets.
"""

from collections import deque
from dataclasses import dataclass

from site_inspection.urls import (
    UrlRejected,
    canonicalize,
    is_binary_destination,
    origin_of,
    split_url,
)
from site_inspection.model import SkipRecord


@dataclass(frozen=True)
class CrawlItem:
    url: str
    depth: int
    discovered_on: str = ""


class Frontier:
    """Breadth-first, same-origin, bounded."""

    def __init__(self, origin, limits, robots=None, log=None):
        self.origin = origin
        self.limits = limits
        self.robots = robots
        self.log = log or (lambda message: None)
        self._queue = deque()
        self.seen = set()
        self.duplicates = 0
        self.visited = []
        self.skips = []
        self.limits_hit = []
        self._base_host = split_url(origin).host
        self._extra_origins = set(limits.extra_origins or ())

    # ------------------------------------------------------------------ public
    def push(self, url, depth, discovered_on=""):
        """Try to enqueue ``url``. Returns a :class:`SkipRecord` when refused."""
        try:
            canonical = canonicalize(url, max_length=self.limits.max_url_length)
        except UrlRejected as rejected:
            return self._skip(url, rejected.reason, rejected.detail, depth, discovered_on)

        if canonical in self.seen:
            self.duplicates += 1
            return None
        if canonical in self.visited:
            self.duplicates += 1
            return None

        if is_binary_destination(canonical):
            return self._skip(canonical, "binary", "file-like link, not a page", depth, discovered_on)

        refused = self._origin_refusal(canonical)
        if refused:
            return self._skip(canonical, "cross_origin", refused, depth, discovered_on)

        if depth > self.limits.max_depth:
            return self._skip(
                canonical,
                "depth",
                f"depth {depth} exceeds max_depth {self.limits.max_depth}",
                depth,
                discovered_on,
            )

        if self.robots is not None and not self.robots.allows(canonical):
            return self._skip(
                canonical,
                "robots",
                "disallowed by robots.txt for our user agent",
                depth,
                discovered_on,
            )

        if self.accepted + len(self._queue) >= self.limits.max_pages:
            if "pages" not in self.limits_hit:
                self.limits_hit.append("pages")
            return self._skip(
                canonical,
                "page_limit",
                f"max_pages {self.limits.max_pages} reached",
                depth,
                discovered_on,
            )

        self.seen.add(canonical)
        self._queue.append(CrawlItem(url=canonical, depth=depth, discovered_on=discovered_on))
        return None

    def refuse(self, url, reason, detail="", depth=0, discovered_on=""):
        """Record a link we will not follow, without pretending it was queued."""
        return self._skip(url, reason, detail, depth, discovered_on)

    def pop(self):
        if not self._queue:
            return None
        item = self._queue.popleft()
        self.visited.append(item.url)
        return item

    @property
    def accepted(self):
        return len(self.visited)

    @property
    def pending(self):
        return len(self._queue)

    def offers(self):
        return list(self.skips)

    # ---------------------------------------------------------------- internal
    def _origin_refusal(self, url):
        """Empty string when the URL is in scope, otherwise why it is not."""
        origin = origin_of(url)
        if origin == self.origin or origin in self._extra_origins:
            return ""
        host = split_url(url).host
        if self.limits.include_subdomains:
            base = self._base_host
            if host == base or host.endswith("." + base):
                return ""
        return f"{origin} is outside {self.origin}"

    def _skip(self, url, reason, detail, depth, discovered_on):
        record = SkipRecord(
            url=url, reason=reason, detail=detail, depth=depth, discovered_on=discovered_on
        )
        self.skips.append(record)
        self.log(f"skip [{reason}] {url}")
        return record
