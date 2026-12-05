"""Assemble one SemanticAnalysis from a validated WebsitePlan.

Deterministic by construction: every collection is sorted, no clock is read and
no network or model is consulted. Two runs over one plan therefore produce
byte-identical JSON, which is a test rather than a hope.

The analysis keeps four things apart that are easy to blur:

* what was observed (with evidence at confidence 1.0, never discounted for
  coverage elsewhere),
* what was inferred from at least two independent signal groups,
* what the generated product would need in order to work, as an *unapproved*
  requirement until the owner says otherwise,
* what could not be concluded at all, recorded in ``unknown_ledger`` with an
  explicit statement about whether absence is a conclusion.
"""

from site_semantics import assumptions as assumption_module
from site_semantics import capabilities as capability_module
from site_semantics import classify, entities as entity_module, signals as catalogue
from site_semantics import workflows as workflow_module
from site_semantics.evidence import EvidenceIndex

SEMANTICS_VERSION = "1.0"
ANALYZER = "site_semantics/1.0"

# Affordances the analyzer looks for on every site. When one is not found the
# absence is recorded, and whether that absence is *conclusive* depends only on
# inspection sufficiency.
CONSIDERED_AFFORDANCES = (
    "cap.add_to_cart",
    "cap.search",
    "cap.account_authentication",
    "cap.cms_authoring",
    "cap.user_content_write",
    "cap.availability_query",
    "cap.newsletter_signup",
    "cap.contact_form",
)


class AnalysisError(ValueError):
    """The plan cannot be analysed."""

    def __init__(self, reason, detail=""):
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason}: {detail}" if detail else reason)


def analyze(plan, *, inspection=None, ledger=None, ledger_rejected=None):
    """Build the semantic analysis for ``plan``."""
    if not isinstance(plan, dict):
        raise AnalysisError("invalid_input", "the plan must be a JSON object")
    if not classify.pages(plan):
        raise AnalysisError("no_pages", "the plan declares no pages to analyse")

    # A ledger may arrive built by hand, so it is re-read entry by entry and
    # bound to this plan's site before it can authorise anything.
    ledger = assumption_module.revalidate(
        ledger if ledger is not None else assumption_module.load([]),
        plan.get("source") or {},
    )
    index = EvidenceIndex(plan)
    sufficiency = classify.sufficiency(plan, inspection)

    entity_candidates, relationships = entity_module.detect(plan, index)
    capability_candidates, intent, counters, hits = capability_module.detect(plan, index, ledger)

    # An observed authoring affordance *is* inventory management as an
    # affordance; it is not evidence that stock is stored.
    observed_writes = [
        entity for entity in entity_candidates if any((entity.get("write_evidence") or {}).values())
    ]
    if observed_writes:
        capability_candidates.append(
            {
                "id": "cap.inventory_management",
                "name": "inventory_management",
                "label": catalogue.CAPABILITY_LABELS["cap.inventory_management"],
                "kind": "affordance",
                "classification": classify.OBSERVED,
                "basis": "observed",
                "confidence": classify.CONFIDENCE_OBSERVED,
                "signal_groups": ["authoring"],
                "evidence": observed_writes[0]["evidence"][:4],
                "page_ids": list(observed_writes[0]["page_ids"]),
                "signals": [],
                "explanation": (
                    "an authoring control was recorded on a page of this family; what it writes "
                    "to was not exercised"
                ),
                "counters": [],
            }
        )
        capability_candidates.sort(key=lambda item: item["id"])

    workflow_candidates = workflow_module.detect(plan, capability_candidates, index)
    unknown_ledger = _unknown_ledger(capability_candidates, sufficiency, intent)

    source = plan.get("source") or {}
    analysis = {
        "semantics_version": SEMANTICS_VERSION,
        "analyzer": ANALYZER,
        "source": {
            "plan_id": source.get("plan_id", ""),
            "reconstruction_id": source.get("reconstruction_id", ""),
            "url": source.get("url", ""),
            "origin": source.get("origin", ""),
            "plan_version": plan.get("plan_version", ""),
            "spec_version": source.get("spec_version", ""),
            "project_name": (plan.get("project") or {}).get("name", ""),
        },
        "inspection_sufficiency": sufficiency,
        "intent": dict(intent),
        "evidence_index": index.to_dict(),
        "entities": entity_candidates,
        "relationships": relationships,
        "capabilities": capability_candidates,
        "workflows": workflow_candidates,
        "unknown_ledger": unknown_ledger,
        "assumptions": {
            "ledger_version": assumption_module.LEDGER_VERSION,
            "approved": [item.to_dict() for item in ledger.assumptions],
            "rejected": list(ledger.rejected) + list(ledger_rejected or []),
        },
        "counters": list(counters),
        "methods": {
            "evidence": "every finding cites recorded inspection evidence; element evidence is confidence 1.0",
            "inference": "two independent signal groups are required; one group stays unsupported",
            "requirements": "unobserved behaviour is a product requirement and needs explicit approval",
            "absence": "absence is concluded only when inspection sufficiency allows it",
            "vision": "roles are deterministic; no model was consulted",
        },
    }
    analysis["provenance_summary"] = _provenance(analysis, index)
    return analysis


def _unknown_ledger(capabilities, sufficiency, intent):
    """Explicit unknowns: unsupported findings, then considered-but-absent ones."""
    entries = []
    seen = set()
    for capability in capabilities:
        if capability["classification"] != classify.UNKNOWN_UNSUPPORTED:
            continue
        seen.add(capability["id"])
        entry = classify.absence(
            sufficiency,
            scope=capability["kind"],
            capability=capability["id"],
            explanation=capability["explanation"],
        )
        entry["evidence"] = list(capability.get("evidence") or [])
        entries.append(entry)

    detected = {capability["id"] for capability in capabilities}
    for capability_id in CONSIDERED_AFFORDANCES:
        if capability_id in detected:
            continue
        entries.append(
            classify.absence(
                sufficiency,
                scope="affordance",
                capability=capability_id,
                explanation=(
                    f"the '{catalogue.CAPABILITY_LABELS.get(capability_id, capability_id)}' "
                    "affordance was not found in the inspected pages"
                ),
            )
        )

    if not intent.get("commerce"):
        entries.append(
            classify.absence(
                sufficiency,
                scope="intent",
                capability="cap.commerce_entry",
                explanation="no purchase journey was observed",
            )
        )
    if not intent.get("booking"):
        entries.append(
            classify.absence(
                sufficiency,
                scope="intent",
                capability="cap.availability_query",
                explanation="no availability or reservation affordance was observed",
            )
        )
    entries.sort(key=lambda item: (item["scope"], item["capability"]))
    return entries


def _provenance(analysis, index):
    counts = {
        classify.OBSERVED: 0,
        classify.STRONGLY_INFERRED: 0,
        classify.ESSENTIAL_PRODUCT_REQUIREMENT: 0,
        classify.UNKNOWN_UNSUPPORTED: 0,
    }
    for group in ("entities", "relationships", "capabilities", "workflows"):
        for item in analysis.get(group) or []:
            classification = item.get("classification")
            if classification in counts:
                counts[classification] += 1
    evidence_ids = set()
    for group in ("entities", "relationships", "capabilities", "workflows"):
        for item in analysis.get(group) or []:
            evidence_ids.update(
                reference for reference in item.get("evidence") or [] if isinstance(reference, str)
            )
    return {
        "findings": sum(counts.values()),
        "observed": counts[classify.OBSERVED],
        "strongly_inferred": counts[classify.STRONGLY_INFERRED],
        "essential_requirements": counts[classify.ESSENTIAL_PRODUCT_REQUIREMENT],
        "unsupported": counts[classify.UNKNOWN_UNSUPPORTED],
        "evidence_citations": len(evidence_ids),
        "evidence_entries": len(index.order),
        "unknowns": len(analysis.get("unknown_ledger") or []),
        "conclusive_absences": sum(
            1 for entry in analysis.get("unknown_ledger") or [] if entry.get("conclusive")
        ),
    }


def summary(analysis):
    """A short human summary, used by the CLI and the report."""
    sufficiency = analysis.get("inspection_sufficiency") or {}
    provenance = analysis.get("provenance_summary") or {}
    return (
        f"{provenance.get('findings', 0)} finding(s): "
        f"{provenance.get('observed', 0)} observed, "
        f"{provenance.get('strongly_inferred', 0)} strongly inferred, "
        f"{provenance.get('essential_requirements', 0)} requirements, "
        f"{provenance.get('unsupported', 0)} unsupported; "
        f"inspection {sufficiency.get('status', 'unknown')} "
        f"({sufficiency.get('pages_visited', 0)} visited, "
        f"{sufficiency.get('pages_skipped', 0)} not visited)"
    )
