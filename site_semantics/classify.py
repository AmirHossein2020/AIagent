"""Signal matching, evidence confidence and inspection sufficiency.

Three quantities are deliberately kept apart, because conflating them is what
makes an analyser claim more than it saw:

``evidence confidence``
    How certain we are that the cited element exists. A button or a form control
    that the inspection recorded is ``1.0``: it is in the artifact. An incomplete
    crawl does **not** lower it, and nothing here ever does -- a fact observed on
    page three is still a fact when page ninety was never visited.

``inspection sufficiency``
    How much of the site was actually measured. Reported separately, and used for
    exactly one purpose: deciding whether *absence* may be concluded.

``negative-evidence confidence``
    Whether "this feature is not there" can be said at all. It is ``False``
    whenever the crawl was incomplete, because an unvisited area may hold the
    feature. Absence is never asserted from a partial crawl.

Public findings use exactly four classifications (``OBSERVED``,
``STRONGLY_INFERRED``, ``ESSENTIAL_PRODUCT_REQUIREMENT``,
``UNKNOWN_UNSUPPORTED``). The detector state ``affordance`` exists so a control
can be *observed* while the behaviour it implies stays unknown; it never appears
in the artifact.
"""

import re
from dataclasses import dataclass, field

from site_semantics import signals as catalogue
from site_semantics.evidence import EvidenceIndex
from site_spec.hypotheses import inferred_confidence

OBSERVED = "OBSERVED"
STRONGLY_INFERRED = "STRONGLY_INFERRED"
ESSENTIAL_PRODUCT_REQUIREMENT = "ESSENTIAL_PRODUCT_REQUIREMENT"
UNKNOWN_UNSUPPORTED = "UNKNOWN_UNSUPPORTED"

CLASSIFICATIONS = (OBSERVED, STRONGLY_INFERRED, ESSENTIAL_PRODUCT_REQUIREMENT, UNKNOWN_UNSUPPORTED)

# The public classification -> the existing provenance vocabulary, so any value
# embedded in a plan or spec keeps validating.
BASIS_OF = {
    OBSERVED: "observed",
    STRONGLY_INFERRED: "inferred",
    ESSENTIAL_PRODUCT_REQUIREMENT: "inferred",
    UNKNOWN_UNSUPPORTED: "unknown",
}

# Confidence by classification. Evidence confidence, never coverage.
CONFIDENCE_OBSERVED = 1.0
CONFIDENCE_ESSENTIAL = 0.5
CONFIDENCE_UNKNOWN = 0.0

# Channels whose evidence is a specific element: a match there is an
# observation, not a hint.
ELEMENT_CHANNELS = ("interaction", "form", "control", "navigation")

SKIP_REASONS = {
    "depth",
    "page_limit",
    "robots",
    "nofollow",
    "cross_origin",
    "binary",
    "access_controlled",
    "blocked",
}

SUFFICIENT_MIN_PAGES = 4


@dataclass(frozen=True)
class ChannelItem:
    """One piece of readable plan text, with the evidence it came from."""

    channel: str
    text: str
    page_id: str
    ref_kind: str
    ref: str
    excerpt: str = ""


@dataclass
class Hit:
    """One matched signal, with its citations."""

    signal: str
    group: str
    weight: int
    matched: str
    channels: tuple
    evidence: list = field(default_factory=list)
    page_ids: list = field(default_factory=list)

    @property
    def element_level(self):
        return any(channel in ELEMENT_CHANNELS for channel in self.channels)

    def to_dict(self):
        return {
            "signal": self.signal,
            "group": self.group,
            "weight": self.weight,
            "matched": self.matched,
            "channels": list(self.channels),
            "evidence": list(self.evidence),
            "page_ids": list(self.page_ids),
        }


def _value(fact):
    if isinstance(fact, dict):
        return str(fact.get("value") or "")
    return str(fact or "")


def _heading(section):
    text = str(section.get("heading") or "").strip()
    match = re.match(r"^h[1-6]\s*:\s*(.+)$", text)
    return match.group(1).strip() if match else text


def pages(plan):
    """Declared pages, in a stable order."""
    return sorted(
        [page for page in plan.get("pages") or [] if isinstance(page, dict)],
        key=lambda page: str(page.get("id") or ""),
    )


def page_ids(plan):
    return [str(page.get("id") or "") for page in pages(plan) if page.get("id")]


def routes_of(plan):
    return [str(page.get("route") or "") for page in pages(plan) if page.get("route")]


# --------------------------------------------------------------------- channels
def build_channels(plan):
    """Every readable plan string, grouped by channel, in deterministic order."""
    out = {name: [] for name in catalogue.CHANNELS}
    for page in pages(plan):
        page_id = str(page.get("id") or "")
        route = str(page.get("route") or "")
        url = str(page.get("url") or "")
        if not page_id:
            continue
        if route:
            out["route"].append(ChannelItem("route", route, page_id, "page", url or route, route))
        title = _value(page.get("title"))
        if title:
            out["title"].append(ChannelItem("title", title, page_id, "page", url or route, title))
        purpose = _value(page.get("purpose"))
        if purpose:
            out["purpose"].append(ChannelItem("purpose", purpose, page_id, "page", url or route, purpose))
        for section in page.get("sections") or []:
            text = _heading(section)
            if text:
                out["heading"].append(ChannelItem("heading", text, page_id, "page", url or route, text))
        for candidate in (page.get("interactions") or {}).get("candidates") or []:
            label = str(candidate.get("label") or "").strip()
            if not label:
                continue
            css = str(candidate.get("css") or "")
            out["interaction"].append(
                ChannelItem(
                    "interaction",
                    label,
                    page_id,
                    "selector" if css else "page",
                    css or url or route,
                    label,
                )
            )
        for form in page.get("forms") or []:
            label = str(form.get("submit_label") or "").strip()
            action = str(form.get("action") or "")
            reference = action or f"form#{form.get('id') or ''}"
            if label:
                out["form"].append(ChannelItem("form", label, page_id, "form", reference, label))
            for control in form.get("controls") or []:
                parts = [
                    str(control.get("label") or ""),
                    str(control.get("name") or ""),
                    str(control.get("type") or ""),
                ]
                text = " ".join(part for part in parts if part).strip()
                if text:
                    out["control"].append(ChannelItem("control", text, page_id, "form", reference, text))
        for collection in page.get("collections") or []:
            text = str(collection.get("kind") or "")
            if text:
                out["collection"].append(ChannelItem("collection", text, page_id, "page", url or route, text))

    navigation = plan.get("navigation") or {}
    route_by_page = {str(page.get("id")): str(page.get("route")) for page in pages(plan)}
    for menu in ("primary", "footer"):
        for item in navigation.get(menu) or []:
            label = str(item.get("label") or "").strip()
            if not label:
                continue
            page_id = str(item.get("page_id") or "")
            if page_id not in route_by_page:
                page_id = next(
                    (pid for pid, route in route_by_page.items() if route and route == item.get("route")),
                    "",
                )
            if not page_id:
                continue
            target = str(item.get("target") or item.get("route") or "")
            out["navigation"].append(
                ChannelItem("navigation", label, page_id, "link", target or label, label)
            )
    return out


# ----------------------------------------------------------------------- match
def text_hits(index, channels, signal_ids):
    """Match text signals against the channels they declare."""
    hits = []
    for signal_id in sorted(signal_ids):
        spec = catalogue.SIGNALS.get(signal_id)
        if not spec or spec.get("detector"):
            continue
        pattern = catalogue.pattern_of(signal_id)
        # A signal may declare text that disqualifies the match, so an add
        # action is never also read as a cart destination.
        exclude = spec.get("exclude")
        excluded = re.compile(exclude, re.IGNORECASE) if exclude else None
        for channel in spec["channels"]:
            for item in channels.get(channel, []):
                if excluded is not None and excluded.search(item.text):
                    continue
                match = pattern.search(item.text)
                if not match:
                    continue
                reference = index.add(
                    item.ref_kind,
                    item.ref,
                    item.page_id,
                    excerpt=item.excerpt,
                    signal=signal_id,
                    group=spec["group"],
                )
                hits.append(
                    Hit(
                        signal=signal_id,
                        group=spec["group"],
                        weight=int(spec["weight"]),
                        matched=match.group(0)[:80],
                        channels=(channel,),
                        evidence=[reference],
                        page_ids=[item.page_id],
                    )
                )
    return hits


def structural_hit(index, signal_id, ref_kind, ref, page_id, matched, excerpt=""):
    """One detector-produced hit, cited like any other."""
    spec = catalogue.SIGNALS[signal_id]
    reference = index.add(
        ref_kind,
        ref,
        page_id,
        excerpt=excerpt,
        signal=signal_id,
        group=spec["group"],
    )
    return Hit(
        signal=signal_id,
        group=spec["group"],
        weight=int(spec["weight"]),
        matched=str(matched)[:80],
        channels=tuple(spec.get("channels") or ()),
        evidence=[reference],
        page_ids=[page_id],
    )


# -------------------------------------------------------------------- evaluate
def merge(hits):
    """Collapse repeated hits into one per signal, keeping every citation."""
    merged = {}
    order = []
    for hit in sorted(hits, key=lambda item: (item.signal, item.page_ids[:1])):
        entry = merged.get(hit.signal)
        if entry is None:
            entry = merged[hit.signal] = {
                "signal": hit.signal,
                "group": hit.group,
                "weight": hit.weight,
                "matches": [],
                "evidence": [],
                "page_ids": [],
                "element_level": False,
            }
            order.append(hit.signal)
        entry["matches"].append(hit.matched)
        entry["element_level"] = entry["element_level"] or hit.element_level
        for reference in hit.evidence:
            if reference not in entry["evidence"]:
                entry["evidence"].append(reference)
        for page_id in hit.page_ids:
            if page_id and page_id not in entry["page_ids"]:
                entry["page_ids"].append(page_id)
    return [merged[signal] for signal in order]


def independent_groups(groups):
    """Collapse groups that rest on the same observation into one family.

    ``catalogue_routes`` (a route prefix) and ``catalogue_family`` (two sibling
    routes under that prefix) are read from the same route list, so they are one
    observation, not two. Counting them twice would let one fact satisfy the
    two-group inference rule.
    """
    found = []
    for group in groups or ():
        family = catalogue.group_family(group)
        if family not in found:
            found.append(family)
    return found


def evaluate(hits):
    """Classification + evidence confidence for a set of merged hits.

    One signal group is a hint; two independent groups are an inference; a
    specific element is an observation. No amount of signals can turn a page
    heading into a button, and no incompleteness elsewhere lowers the confidence
    of an element that was actually recorded.
    """
    merged = merge(hits)
    groups = []
    score = 0
    for entry in merged:
        if entry["group"] not in groups:
            groups.append(entry["group"])
            score += entry["weight"]
    independent = independent_groups(groups)
    element = any(entry["element_level"] for entry in merged)
    evidence = []
    for entry in merged:
        for reference in entry["evidence"]:
            if reference not in evidence:
                evidence.append(reference)

    if not merged:
        classification = UNKNOWN_UNSUPPORTED
        confidence = CONFIDENCE_UNKNOWN
        explanation = "no signal for this capability was found in the plan"
    elif element:
        classification = OBSERVED
        confidence = CONFIDENCE_OBSERVED
        explanation = "a control or form was recorded by the inspection; its effect was not exercised"
    elif len(independent) >= 2:
        classification = STRONGLY_INFERRED
        confidence = inferred_confidence(len(independent), score)
        explanation = f"{len(independent)} independent signal groups agree ({', '.join(independent)})"
    else:
        classification = UNKNOWN_UNSUPPORTED
        confidence = CONFIDENCE_UNKNOWN
        explanation = (
            "only one signal group matched and it is not a specific element, "
            "so this stays unsupported"
        )
    return {
        "classification": classification,
        "confidence": confidence,
        "signal_groups": groups,
        "score": score,
        "evidence": evidence,
        "signals": merged,
        "explanation": explanation,
    }


# ---------------------------------------------------------------- sufficiency
def sufficiency(plan, inspection=None):
    """How complete the inspection was, and whether absence may be concluded."""
    visited = len(pages(plan))
    unknowns = [entry for entry in plan.get("unknowns") or [] if isinstance(entry, dict)]
    skipped = [entry for entry in unknowns if str(entry.get("reason") or "") in SKIP_REASONS]
    reasons = sorted({str(entry.get("reason")) for entry in skipped})
    limits_hit = []
    if isinstance(inspection, dict):
        limits_hit = [str(item) for item in inspection.get("limits_hit") or []]
        skipped_count = len(inspection.get("skipped") or [])
    else:
        skipped_count = len(skipped)

    if visited == 0:
        status = "insufficient"
    elif visited < 2:
        status = "insufficient"
    elif skipped_count == 0 and visited >= SUFFICIENT_MIN_PAGES:
        status = "sufficient"
    else:
        status = "partial"

    detail = []
    if skipped_count:
        detail.append(f"{skipped_count} discovered destination(s) were not inspected ({', '.join(reasons) or 'listed in unknowns'})")
    if limits_hit:
        detail.append("inspection limits reached: " + ", ".join(sorted(limits_hit)))
    if status == "insufficient":
        detail.append(f"only {visited} page(s) were inspected")

    total = visited + skipped_count
    return {
        "status": status,
        "pages_visited": visited,
        "pages_skipped": skipped_count,
        "limits_hit": sorted(limits_hit),
        "skip_reasons": reasons,
        "coverage_ratio": round(visited / total, 3) if total else 0.0,
        # The only field that may license "this feature is absent".
        "negative_conclusion_allowed": status == "sufficient",
        "reasons": detail,
    }


def absence(analysis_sufficiency, scope, capability, explanation):
    """A ledger entry for something that could not be concluded.

    When the crawl was incomplete the entry says so instead of asserting that
    the feature does not exist.
    """
    allowed = bool(analysis_sufficiency.get("negative_conclusion_allowed"))
    text = explanation
    if not allowed:
        text += (
            " Absence is not concluded: the inspection did not cover the whole site, "
            "so the feature may exist in an unvisited area."
        )
    return {
        "scope": scope,
        "capability": capability,
        "classification": UNKNOWN_UNSUPPORTED,
        "conclusive": allowed,
        "explanation": text,
    }
