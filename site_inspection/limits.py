"""Every limit the inspection obeys, in one place, with safe defaults.

Limits are data, not prose: each one is enforced by the stage that owns it, and a
test can lower any of them to exercise the enforcement path. The defaults are
conservative on purpose -- a first inspection of an unknown site should be cheap
and polite, not exhaustive.
"""

from dataclasses import dataclass, field, replace

from site_inspection.urls import AddressPolicy

# Sent on every request, including robots.txt. Descriptive and stable: a site
# operator must be able to identify and block this agent.
USER_AGENT = (
    "AIDeveloper-SiteInspection/1.0 "
    "(+phase-2 inspection core; obeys robots.txt; bounded crawl)"
)


@dataclass(frozen=True)
class InspectionLimits:
    """Bounded, polite inspection. Every field is enforced somewhere."""

    # --- scope -----------------------------------------------------------
    max_pages: int = 12
    max_depth: int = 2
    # Same-origin crawl only. Widening to subdomains is explicit and recorded.
    include_subdomains: bool = False
    # Extra hosts allowed as *crawl* targets (never granted automatically).
    extra_origins: tuple[str, ...] = ()

    # --- time ------------------------------------------------------------
    navigation_timeout_ms: int = 20_000
    extraction_timeout_ms: int = 10_000
    # Wall clock for the whole inspection, including browser startup.
    deadline_seconds: float = 180.0
    # Per-host politeness when robots.txt declares no Crawl-delay.
    politeness_delay_seconds: float = 1.0
    # How long to wait for a page to stop mutating after DOMContentLoaded.
    settle_timeout_ms: int = 2_000

    # --- size ------------------------------------------------------------
    max_document_bytes: int = 4 * 1024 * 1024
    max_redirects: int = 5
    max_url_length: int = 2048

    # --- browser ---------------------------------------------------------
    headless: bool = True
    viewport: tuple[int, int] = (1280, 900)
    mobile_viewport: tuple[int, int] = (390, 844)
    # Measure a phone-width layout for every page (one resize, no reload).
    measure_mobile: bool = True
    # Proxy subresources through the guard so redirect hops are validated too.
    intercept_subresources: bool = True
    # Only sequential crawling is supported: the sync Playwright API is not
    # thread-safe. Values above 1 are clamped and reported, never faked.
    max_concurrency: int = 1

    # --- artifacts -------------------------------------------------------
    capture_screenshots: bool = True

    # --- security --------------------------------------------------------
    address_policy: AddressPolicy = field(default_factory=AddressPolicy)

    user_agent: str = USER_AGENT

    def to_dict(self):
        """The limits as recorded in the inspection result."""
        return {
            "max_pages": self.max_pages,
            "max_depth": self.max_depth,
            "include_subdomains": self.include_subdomains,
            "extra_origins": list(self.extra_origins),
            "navigation_timeout_ms": self.navigation_timeout_ms,
            "extraction_timeout_ms": self.extraction_timeout_ms,
            "deadline_seconds": self.deadline_seconds,
            "politeness_delay_seconds": self.politeness_delay_seconds,
            "settle_timeout_ms": self.settle_timeout_ms,
            "max_document_bytes": self.max_document_bytes,
            "max_redirects": self.max_redirects,
            "max_url_length": self.max_url_length,
            "headless": self.headless,
            "viewport": list(self.viewport),
            "mobile_viewport": list(self.mobile_viewport),
            "measure_mobile": self.measure_mobile,
            "intercept_subresources": self.intercept_subresources,
            "max_concurrency": self.max_concurrency,
            "capture_screenshots": self.capture_screenshots,
            "user_agent": self.user_agent,
        }

    def replace(self, **changes):
        return replace(self, **changes)

    def validated(self):
        """Clamp values that cannot be honoured, so the record never lies."""
        notes = []
        pages = max(1, int(self.max_pages))
        depth = max(0, int(self.max_depth))
        concurrency = max(1, int(self.max_concurrency))
        if concurrency > 1:
            notes.append(
                "max_concurrency clamped to 1: the synchronous Playwright API is "
                "not thread-safe, so crawling is sequential in Phase 2"
            )
            concurrency = 1
        if pages > 50:
            notes.append(f"max_pages clamped from {self.max_pages} to 50 (hard ceiling)")
            pages = 50
        if depth > 4:
            notes.append(f"max_depth clamped from {self.max_depth} to 4 (hard ceiling)")
            depth = 4
        deadline = max(1.0, float(self.deadline_seconds))
        clone = replace(
            self,
            max_pages=pages,
            max_depth=depth,
            max_concurrency=concurrency,
            deadline_seconds=deadline,
        )
        return clone, notes
