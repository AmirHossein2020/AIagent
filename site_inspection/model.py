"""The evidence model and the two records an inspection produces.

Phase 1's rule is enforced here rather than documented: a value that claims to be
``observed`` must carry at least one piece of evidence, and a value that is only
``inferred`` must say how confident it is. Both are hard errors at construction
time, so a later report cannot quietly present a guess as a fact. ``unknown`` is
legal only where the inspector records that something could not be measured.
"""

from dataclasses import dataclass, field
from typing import Any

BASIS_OBSERVED = "observed"
BASIS_INFERRED = "inferred"
BASIS_UNKNOWN = "unknown"
BASES = (BASIS_OBSERVED, BASIS_INFERRED, BASIS_UNKNOWN)

EVIDENCE_KINDS = (
    "page",            # the page as a whole: URL, status, title
    "selector",        # a DOM element addressed by a stable CSS path
    "screenshot",      # a captured image file
    "computed-style",  # a computed style value read from the rendered DOM
    "form",            # a form and its controls
    "link",            # an anchor or a navigation region
    "header",          # an HTTP response header
    "asset",           # an image, stylesheet, icon or font reference
)


def evidence(kind, ref, page="", excerpt=""):
    """One piece of evidence. ``ref`` is a CSS path, URL, header or file path."""
    if kind not in EVIDENCE_KINDS:
        raise ValueError(f"unknown evidence kind '{kind}'; expected one of {EVIDENCE_KINDS}")
    if not isinstance(ref, str) or not ref.strip():
        raise ValueError(f"evidence of kind '{kind}' needs a non-empty ref")
    item = {"kind": kind, "ref": ref.strip()}
    if page:
        item["page"] = page
    if excerpt:
        item["excerpt"] = str(excerpt)[:200]
    return item


def fact(value, basis=BASIS_OBSERVED, evidence=(), confidence=None, note=""):
    """A value plus how we know it.

    ``basis="observed"`` without evidence, and ``basis="inferred"`` without a
    confidence, are programming errors in the inspector -- not report issues --
    so they raise instead of degrading the artifact.
    """
    if basis not in BASES:
        raise ValueError(f"unknown basis '{basis}'; expected one of {BASES}")
    if isinstance(evidence, (str, bytes)) or not isinstance(evidence, (list, tuple, type(None))):
        # The commonest way to get this wrong is passing the confidence in the
        # evidence position; say so instead of failing inside dict().
        raise TypeError(
            "fact(evidence=...) takes a list of evidence items, got "
            f"{type(evidence).__name__}; pass confidence= by keyword"
        )
    items = [dict(item) for item in evidence or ()]
    wrapped: dict[str, Any] = {"value": value, "basis": basis}
    if basis == BASIS_OBSERVED and not items:
        raise ValueError(f"an observed fact needs evidence: {value!r}")
    if basis == BASIS_INFERRED:
        if confidence is None:
            raise ValueError(f"an inferred fact needs a confidence: {value!r}")
        if not 0.0 <= float(confidence) <= 1.0:
            raise ValueError(f"confidence {confidence} outside 0..1")
        wrapped["confidence"] = round(float(confidence), 2)
    if items:
        wrapped["evidence"] = items
    if note:
        wrapped["note"] = str(note)[:240]
    return wrapped


def is_fact(value):
    return isinstance(value, dict) and "basis" in value and "value" in value


def walk_facts(node, path=""):
    """Yield ``(path, fact)`` for every Fact in a nested structure."""
    if is_fact(node):
        yield path, node
        return
    if isinstance(node, dict):
        for key, child in node.items():
            yield from walk_facts(child, f"{path}.{key}" if path else str(key))
    elif isinstance(node, list):
        for index, child in enumerate(node):
            yield from walk_facts(child, f"{path}[{index}]")


@dataclass
class SkipRecord:
    """A URL that was discovered but deliberately not inspected."""

    url: str
    reason: str
    detail: str = ""
    depth: int = 0
    discovered_on: str = ""

    def to_dict(self):
        item = {"url": self.url, "reason": self.reason, "depth": self.depth}
        if self.detail:
            item["detail"] = self.detail
        if self.discovered_on:
            item["discovered_on"] = self.discovered_on
        return item


@dataclass
class BlockedRecord:
    """A request the browser tried to make and the guard refused."""

    url: str
    reason: str
    detail: str = ""
    resource_type: str = ""
    phase: str = ""  # "document" | "subresource"

    def to_dict(self):
        item = {"url": self.url, "reason": self.reason, "phase": self.phase}
        if self.resource_type:
            item["resource_type"] = self.resource_type
        if self.detail:
            item["detail"] = self.detail
        return item


@dataclass
class PageRecord:
    """One inspected page: measurements plus the facts an analyst may cite."""

    requested_url: str
    url: str
    status: int
    depth: int
    elapsed_seconds: float
    # The page whose link brought the crawler here (empty for an entry URL).
    discovered_on: str = ""
    identity: dict = field(default_factory=dict)
    structure: dict = field(default_factory=dict)
    forms: list = field(default_factory=list)
    controls: dict = field(default_factory=dict)
    tables: list = field(default_factory=list)
    lists: list = field(default_factory=list)
    assets: dict = field(default_factory=dict)
    styles: dict = field(default_factory=dict)
    interactions: dict = field(default_factory=dict)
    links: dict = field(default_factory=dict)
    responsive: list = field(default_factory=list)
    screenshot: str = ""
    content_type: str = ""
    body_bytes: int = 0
    redirects: list = field(default_factory=list)
    console_errors: list = field(default_factory=list)
    failed_requests: list = field(default_factory=list)
    unavailable: list = field(default_factory=list)
    error: str = ""

    @property
    def ok(self):
        return not self.error

    @property
    def origin(self):
        from urllib.parse import urlsplit

        parts = urlsplit(self.url)
        return f"{parts.scheme}://{parts.netloc}" if parts.netloc else ""

    def facts(self):
        """Every Fact on this page, for coverage accounting."""
        for group in ("identity", "structure", "assets", "styles", "interactions"):
            yield from walk_facts(getattr(self, group), group)
        for index, form in enumerate(self.forms):
            yield from walk_facts(form, f"forms[{index}]")

    def to_dict(self):
        data = {
            "requested_url": self.requested_url,
            "url": self.url,
            "status": self.status,
            "depth": self.depth,
            "discovered_on": self.discovered_on,
            "elapsed_seconds": self.elapsed_seconds,
            "identity": self.identity,
            "structure": self.structure,
            "forms": self.forms,
            "controls": self.controls,
            "tables": self.tables,
            "lists": self.lists,
            "assets": self.assets,
            "styles": self.styles,
            "interactions": self.interactions,
            "links": self.links,
            "responsive": self.responsive,
            "screenshot": self.screenshot,
            "content_type": self.content_type,
            "body_bytes": self.body_bytes,
            "redirects": self.redirects,
            "console_errors": self.console_errors[:10],
            "failed_requests": self.failed_requests[:10],
            "unavailable": self.unavailable,
        }
        if self.error:
            data["error"] = self.error
        return data


@dataclass
class InspectionResult:
    """Everything one inspection observed, including what it refused to."""

    requested_url: str
    entry_url: str = ""
    origin: str = ""
    started_at: str = ""
    finished_at: str = ""
    duration_seconds: float = 0.0
    limits: dict = field(default_factory=dict)
    limits_hit: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    robots: dict = field(default_factory=dict)
    pages: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    blocked_requests: list = field(default_factory=list)
    rebinds: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    spec_version: str = "1.0"

    # ---------------------------------------------------------------- derived
    @property
    def inspected_pages(self):
        return [page for page in self.pages if page.ok]

    @property
    def failed_pages(self):
        return [page for page in self.pages if not page.ok]

    def coverage(self):
        """How much of what was recorded carries evidence."""
        observed = inferred = unknown = with_evidence = 0
        for page in self.pages:
            for _, item in page.facts():
                basis = item.get("basis")
                if basis == BASIS_OBSERVED:
                    observed += 1
                    if item.get("evidence"):
                        with_evidence += 1
                elif basis == BASIS_INFERRED:
                    inferred += 1
                else:
                    unknown += 1
        total = observed + inferred + unknown
        return {
            "facts": total,
            "observed": observed,
            "inferred": inferred,
            "unknown": unknown,
            "with_evidence": with_evidence,
            "evidence_ratio": round(with_evidence / observed, 3) if observed else 0.0,
            "inferred_ratio": round(inferred / total, 3) if total else 0.0,
        }

    def summary(self):
        pages = self.inspected_pages
        return {
            "requested_url": self.requested_url,
            "entry_url": self.entry_url,
            "origin": self.origin,
            "duration_seconds": round(self.duration_seconds, 2),
            "pages_inspected": len(pages),
            "pages_failed": len(self.failed_pages),
            "pages_skipped": len(self.skipped),
            "blocked_requests": len(self.blocked_requests),
            "commands": sum(len(page.forms) for page in pages),
            "forms": sum(len(page.forms) for page in pages),
            "tables": sum(len(page.tables) for page in pages),
            "images": sum(len(page.assets.get("images", [])) for page in pages),
            "stylesheets": sum(len(page.assets.get("stylesheets", [])) for page in pages),
            "internal_links": sum(page.links.get("internal", 0) for page in pages),
            "evidence": self.coverage(),
            "limits_hit": list(self.limits_hit),
        }

    def to_dict(self):
        return {
            "inspection_version": self.spec_version,
            "requested_url": self.requested_url,
            "entry_url": self.entry_url,
            "origin": self.origin,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_seconds": round(self.duration_seconds, 2),
            "limits": self.limits,
            "limits_hit": self.limits_hit,
            "notes": self.notes,
            "robots": self.robots,
            "summary": self.summary(),
            "pages": [page.to_dict() for page in self.pages],
            "skipped": [item.to_dict() for item in self.skipped],
            "blocked_requests": [item.to_dict() for item in self.blocked_requests],
            "rebinds": self.rebinds,
            "errors": self.errors,
        }

    # ------------------------------------------------------------ validation
    def evidence_problems(self):
        """Every place where the artifact would misrepresent its own certainty."""
        problems = []
        for page in self.pages:
            for path, item in page.facts():
                basis = item.get("basis")
                if basis == BASIS_OBSERVED and not item.get("evidence"):
                    problems.append(f"{page.url}: {path} is observed without evidence")
                if basis == BASIS_INFERRED and item.get("confidence") is None:
                    problems.append(f"{page.url}: {path} is inferred without confidence")
                for ref in item.get("evidence", []):
                    if ref.get("kind") == "selector" and not ref.get("ref"):
                        problems.append(f"{page.url}: {path} has an empty selector ref")
        return problems
