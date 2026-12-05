"""Evidence references: the only currency a finding may be paid in.

Every finding in a semantic analysis cites evidence. A citation is not prose: it
is ``{kind, ref, page, page_id, ...}`` where ``kind`` comes from the inspection's
own closed vocabulary (:data:`site_inspection.model.EVIDENCE_KINDS`) and the page
must be a page the plan actually declares. Both rules are enforced here at
construction time, so an analysis cannot be built that points at a selector on a
page nobody inspected.

Reference ids are assigned in insertion order and are stable because every
detector walks the plan in a fixed, sorted order.
"""

from dataclasses import dataclass, field

from site_inspection.model import EVIDENCE_KINDS

EVIDENCE_PREFIX = "ev-"


class EvidenceError(ValueError):
    """A citation that would not survive the plan's own validator."""


@dataclass
class EvidenceIndex:
    """An ordered collection of citations, addressable by id."""

    plan: dict
    items: dict = field(default_factory=dict)
    order: list = field(default_factory=list)
    _seen: dict = field(default_factory=dict)
    page_url: dict = field(default_factory=dict)
    page_route: dict = field(default_factory=dict)

    def __post_init__(self):
        self.page_url = {}
        self.page_route = {}
        for page in (self.plan or {}).get("pages") or []:
            if not isinstance(page, dict):
                continue
            page_id = str(page.get("id") or "")
            if page_id:
                self.page_url[page_id] = str(page.get("url") or "")
                self.page_route[page_id] = str(page.get("route") or "")

    # ------------------------------------------------------------------ build
    def add(self, kind, ref, page_id="", excerpt="", signal="", group=""):
        """Register one citation and return its id (deduplicated)."""
        if kind not in EVIDENCE_KINDS:
            raise EvidenceError(
                f"unknown evidence kind {kind!r}; expected one of {EVIDENCE_KINDS}"
            )
        text = str(ref or "").strip()
        if not text:
            raise EvidenceError(f"evidence of kind {kind!r} needs a non-empty ref")
        page_id = str(page_id or "")
        if not page_id:
            raise EvidenceError(
                f"evidence of kind {kind!r} must name the plan page it was observed on"
            )
        if page_id not in self.page_url:
            raise EvidenceError(
                f"evidence names page {page_id!r}, which the plan does not declare"
            )
        key = (kind, text, page_id, str(signal or ""))
        if key in self._seen:
            return self._seen[key]
        identifier = f"{EVIDENCE_PREFIX}{len(self.order) + 1:04d}"
        item = {"kind": kind, "ref": text, "page": self.page_url[page_id], "page_id": page_id}
        if excerpt:
            item["excerpt"] = str(excerpt)[:200]
        if signal:
            item["signal"] = str(signal)
        if group:
            item["group"] = str(group)
        self.items[identifier] = item
        self.order.append(identifier)
        self._seen[key] = identifier
        return identifier

    def add_page(self, page_id, excerpt="", signal="", group=""):
        """A page-level citation (the page itself is the evidence)."""
        url = self.page_url.get(str(page_id), "")
        return self.add("page", url, page_id, excerpt=excerpt, signal=signal, group=group)

    # ------------------------------------------------------------------ read
    def resolve(self, identifiers):
        """The citation objects for ``identifiers``, in the given order."""
        resolved = []
        for identifier in identifiers or []:
            item = self.items.get(identifier)
            if item is not None:
                resolved.append(dict(item))
        return resolved

    def ids_for_group(self, group):
        return [
            identifier
            for identifier in self.order
            if self.items[identifier].get("group") == group
        ]

    def to_dict(self):
        return {identifier: dict(self.items[identifier]) for identifier in self.order}

    # ----------------------------------------------------------------- checks
    def problems(self):
        """Every way the index would fail the plan's own evidence rules."""
        found = []
        for identifier in self.order:
            item = self.items[identifier]
            if item.get("kind") not in EVIDENCE_KINDS:
                found.append(f"{identifier}: unknown kind {item.get('kind')!r}")
            if not str(item.get("ref") or "").strip():
                found.append(f"{identifier}: empty ref")
            page_id = item.get("page_id")
            if page_id not in self.page_url:
                found.append(f"{identifier}: page {page_id!r} is not declared by the plan")
            elif item.get("page") != self.page_url.get(page_id):
                found.append(f"{identifier}: page URL does not match page {page_id!r}")
        return found


def evidence_kinds():
    """The closed vocabulary, re-exported for validators and tests."""
    return tuple(EVIDENCE_KINDS)
