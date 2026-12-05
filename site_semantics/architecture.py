"""The architecture decision: a pure function over a SemanticAnalysis.

No I/O, no clock, no model, no network. Given one analysis it returns one of two
architectures and one of three states, and it says which rule decided, what it
refused to include, and whether the result may be generated at all.

Two rules shape this module:

* **A backend must be authorised.** An observed button never authorises one.
  Only observed write affordances or assumptions that survive re-validation --
  explicit, site-bound, internally consistent -- do.
* **A blocked decision is not generatable.** ``generation_route`` is empty and
  ``executable`` is false unless the decision is ``decided``; a ``provisional``
  demo becomes generatable only through :func:`generation_gate` with an explicit
  acknowledgement. Nothing can read ``frontend_only`` as permission to build.

Resources are derived from the *capabilities* that were authorised, through
:data:`signals.CAPABILITY_RESOURCES`, and never from the free-text
``permitted_resources`` list on an approval.
"""

from site_semantics import assumptions as assumption_module
from site_semantics import classify, signals as catalogue

DECISION_VERSION = "1.1"

ARCHITECTURES = ("frontend_only", "full_stack")
STATES = ("decided", "provisional", "needs_user_input")

# Only these routes may be executed. An empty route means "do not generate".
EXECUTABLE_ROUTES = ("static_reconstruction", "full_stack_website")

# Requirement groups and the rule that authorises each one.
RULE_ORDER = (
    ("R2_OBSERVED_WRITES", "an authoring control was observed on a content family"),
    ("R1_COMMERCE_TRANSACTION", "a purchase journey is observed or an approved assumption permits it"),
    ("R3_RESERVATION_WRITES", "an availability control is observed AND a reservation requirement is approved"),
    ("R4_ACCOUNT_WRITES", "an account requirement is approved"),
    ("R5_CMS_WRITES", "a content-authoring requirement is approved"),
    ("R6_USER_CONTENT_WRITES", "a visitor-content requirement is approved"),
    ("R7_PAYMENT_APPROVED", "payment processing was separately approved (never implied by a cart)"),
    ("R7_READ_ONLY_PRODUCT", "the reference is read-only content with no storage requirement"),
    ("R8_STATIC_DEFAULT", "no storage requirement was observed or approved"),
)


def decide(analysis, *, allow_demo=False):
    """Return an ArchitectureDecision for ``analysis``.

    ``allow_demo`` is the *only* way a commerce or booking reference becomes a
    frontend-only outcome without an approved assumption. It produces a clearly
    labelled ``provisional`` demo that is still **not executable** until a caller
    passes it through :func:`generation_gate` with ``acknowledge_demo=True``.
    """
    capabilities = {item["id"]: item for item in analysis.get("capabilities") or []}
    entities = [item for item in analysis.get("entities") or []]
    intent = analysis.get("intent") or {}
    counters = list(analysis.get("counters") or [])
    source = analysis.get("source") or {}

    # Re-authorise from the artifact itself. ``assumption_status`` is a claim;
    # these entries are the proof, and an entry that no longer validates or that
    # is bound to another site authorises nothing.
    entries = (analysis.get("assumptions") or {}).get("approved") or []
    trusted = assumption_module.load(entries)
    permits = {}
    for assumption in trusted.assumptions:
        if not assumption.binds(source):
            continue
        for capability in assumption.permitted_capabilities:
            permits.setdefault(capability, assumption.assumption_id)

    approved = {
        capability_id: item
        for capability_id, item in capabilities.items()
        if item.get("assumption_status") == "approved"
        and item.get("assumption_id")
        and permits.get(capability_id) == item.get("assumption_id")
    }
    unresolved = [
        capability_id
        for capability_id, item in capabilities.items()
        if item.get("classification") == classify.ESSENTIAL_PRODUCT_REQUIREMENT
        and item.get("assumption_status") == "unapproved"
    ]
    write_entities = [
        entity for entity in entities if any((entity.get("write_evidence") or {}).values())
    ]

    fired = []
    rule_id = ""
    required = []
    resources = []
    rationale = []
    # Whether the rule that fired needs a backend. Read-only rules never do;
    # setting this explicitly is what stops "frontend-only" from turning into a
    # backend by falling through the branches below.
    wants_backend = False

    if write_entities:
        rule_id = "R2_OBSERVED_WRITES"
        wants_backend = True
        fired.append(rule_id)
        required = ["cap.inventory_management"]
        rationale.append(
            "an authoring control was observed, so the generated product must store what it writes: "
            + ", ".join(sorted({entity["name"] for entity in write_entities}))
        )

    if not rule_id and intent.get("commerce"):
        authorising = [item for key, item in approved.items() if key in catalogue.COMMERCE_REQUIREMENTS]
        if authorising:
            rule_id = "R1_COMMERCE_TRANSACTION"
            wants_backend = True
            fired.append(rule_id)
            required = sorted({item["id"] for item in authorising})
            rationale.append(
                "a purchase journey is observed and an approved assumption permits exactly "
                + ", ".join(required)
            )

    if not rule_id and intent.get("booking"):
        authorising = [item for key, item in approved.items() if key in catalogue.BOOKING_REQUIREMENTS]
        if authorising:
            rule_id = "R3_RESERVATION_WRITES"
            wants_backend = True
            fired.append(rule_id)
            required = sorted({item["id"] for item in authorising})
            rationale.append(
                "an availability control is observed and a reservation requirement is approved"
            )

    if not rule_id:
        for capability_id, rule, label in (
            ("cap.account_persistence", "R4_ACCOUNT_WRITES", "account"),
            ("cap.cms_persistence", "R5_CMS_WRITES", "content authoring"),
            ("cap.user_content_persistence", "R6_USER_CONTENT_WRITES", "visitor content"),
            ("cap.payment_processing", "R7_PAYMENT_APPROVED", "payment"),
        ):
            if capability_id in approved:
                rule_id = rule
                wants_backend = True
                fired.append(rule_id)
                required = [capability_id]
                rationale.append(f"the {label} requirement is explicitly approved and bounded")
                break

    provisional = False
    demo = False
    blocking = ""
    if not rule_id:
        if intent.get("commerce") or intent.get("booking"):
            if allow_demo:
                rule_id = "R8_STATIC_DEFAULT"
                fired.append(rule_id)
                provisional = True
                demo = True
                rationale.append(
                    "a demo frontend was explicitly requested; the purchase/reservation journey is "
                    "rendered without claiming a backend"
                )
            else:
                rule_id = "R1_COMMERCE_TRANSACTION" if intent.get("commerce") else "R3_RESERVATION_WRITES"
                fired.append(rule_id + ":blocked")
                blocking = (
                    "the reference needs an operational workflow the inspection never exercised "
                    f"({', '.join(unresolved) or 'a purchase or reservation journey'}); "
                    "an explicit product assumption is required before anything is built"
                )
                rationale.append(blocking)
        else:
            rule_id = "R7_READ_ONLY_PRODUCT" if _is_read_only(analysis) else "R8_STATIC_DEFAULT"
            fired.append(rule_id)
            rationale.append(
                "no storage requirement was observed and none was approved, so the reconstruction is "
                "frontend-only"
            )

    if not blocking and wants_backend:
        # Every independently approved requirement joins the scope, so an
        # approval can never sit outside it while the decision claims it was
        # excluded.
        extra = sorted(
            capability_id
            for capability_id, item in approved.items()
            if item.get("classification") == classify.ESSENTIAL_PRODUCT_REQUIREMENT
        )
        required = sorted(set(required) | set(extra))
        resources = expected_resources(required, write_entities)

    executable = False
    generation_route = ""
    conditions = []
    if blocking:
        architecture = "frontend_only"
        state = "needs_user_input"
        confidence = 0.0
        required = []
        resources = []
        conditions = [
            "an explicitly approved product assumption must permit the operational workflow, "
            "bound to this reference"
        ]
    elif provisional:
        architecture = "frontend_only"
        state = "provisional"
        confidence = 0.45
        required = []
        resources = []
        conditions = [
            "the caller must acknowledge a frontend-only demo via "
            "generation_gate(decision, acknowledge_demo=True); no order, reservation or "
            "account will be recorded"
        ]
    elif not wants_backend:
        architecture = "frontend_only"
        state = "decided"
        confidence = 0.8
        required = []
        resources = []
        executable = True
        generation_route = "static_reconstruction"
    else:
        architecture = "full_stack"
        state = "decided"
        confidence = 0.85
        executable = True
        generation_route = "full_stack_website"

    scope = _scope(architecture, resources, capabilities, required, write_entities)
    decision = {
        "decision_version": DECISION_VERSION,
        "architecture": architecture,
        "decision_state": state,
        "executable": executable,
        "confidence": confidence,
        "rule_id": rule_id,
        "fired_rules": fired,
        "rationale": "; ".join(rationale),
        "blocking_reason": blocking,
        "generation_conditions": conditions,
        "required_capabilities": sorted(required),
        "unresolved_requirements": sorted(unresolved),
        "backend_scope": scope,
        "excluded_capabilities": scope["excluded_capabilities"],
        "assumptions": sorted(
            {
                approved[capability_id].get("assumption_id", "")
                for capability_id in sorted(approved)
                if approved[capability_id].get("assumption_id")
            }
        ),
        "evidence": _evidence(analysis, required, entities, write_entities),
        "counters": counters,
        "reversal_conditions": _reversal(architecture, required, approved),
        "generation_route": generation_route,
        "demo": demo,
        "analysis_version": analysis.get("semantics_version", ""),
        "plan_id": source.get("plan_id", ""),
    }
    return decision


def generation_gate(decision, *, acknowledge_demo=False):
    """Whether a decision may start generation, and at which route.

    Fail-closed: an unknown state, a blocked decision, a missing route or a
    provisional demo without an explicit acknowledgement all return
    ``allowed: False`` with an empty route. Callers must use this instead of
    reading ``architecture`` or ``generation_route`` directly.
    """
    state = decision.get("decision_state")
    route = str(decision.get("generation_route") or "")
    reasons = []
    demo = False
    if state == "needs_user_input":
        reasons.append(decision.get("blocking_reason") or "the decision is blocked")
    elif state == "provisional":
        if not acknowledge_demo:
            reasons.append(
                "the decision is provisional: acknowledge the frontend-only demo explicitly"
            )
        else:
            demo = True
            route = "static_reconstruction"
    elif state == "decided":
        if route not in EXECUTABLE_ROUTES:
            reasons.append("the decision does not expose an executable generation route")
    else:
        reasons.append(f"unknown decision state {state!r}")
    if route and route not in EXECUTABLE_ROUTES:
        reasons.append(f"unknown generation route {route!r}")
    allowed = bool(route) and not reasons
    return {
        "allowed": allowed,
        "route": route if allowed else "",
        "architecture": decision.get("architecture", ""),
        "decision_state": state,
        "demo": demo,
        "reasons": reasons,
    }


def expected_resources(required, write_entities):
    """The resources the authorised capabilities own, and nothing else.

    A resource exists here only because a required capability maps to it, or
    because an observed authoring form made an entity writable (which is what
    ``cap.inventory_management`` means).
    """
    names = set()
    for capability_id in required or ():
        names.update(catalogue.resources_for(capability_id))
    if "cap.inventory_management" in (required or ()):
        names.update(str(entity.get("name")) for entity in write_entities or () if entity.get("name"))
    return sorted(names)


def _is_read_only(analysis):
    capabilities = analysis.get("capabilities") or []
    return not any(
        item.get("classification") == classify.ESSENTIAL_PRODUCT_REQUIREMENT
        for item in capabilities
    )


def _scope(architecture, resources, capabilities, required, write_entities):
    """A bounded backend scope, or an explicitly empty one."""
    excluded_capabilities = sorted(
        capability_id
        for capability_id in catalogue.COMMERCE_OUT_OF_SCOPE
        if capability_id not in required
    )
    if architecture != "full_stack":
        return {
            "bounded": True,
            "resources": [],
            "write_operations": [],
            "explicitly_excluded": [],
            "excluded_capabilities": [],
            "note": "no backend is generated, so no resource or write operation is proposed",
        }
    write_operations = []
    for entity in write_entities:
        for operation, present in sorted((entity.get("write_evidence") or {}).items()):
            if present:
                write_operations.append(f"{entity['name']}.{operation}")
    for resource in resources:
        if not any(operation.startswith(f"{resource}.") for operation in write_operations):
            write_operations.append(f"{resource}.create")
    excluded = []
    for capability_id in excluded_capabilities:
        excluded.append(
            f"{catalogue.CAPABILITY_LABELS.get(capability_id, capability_id)} "
            "(not approved; a cart approval does not authorise it)"
        )
    for capability_id in (
        "cap.account_persistence",
        "cap.cms_persistence",
        "cap.user_content_persistence",
    ):
        if capability_id not in required and capability_id in capabilities:
            excluded.append(f"{catalogue.CAPABILITY_LABELS.get(capability_id, capability_id)} (not approved)")
    return {
        "bounded": True,
        "resources": sorted(set(resources)),
        "write_operations": sorted(set(write_operations)),
        "explicitly_excluded": sorted(set(excluded)),
        "excluded_capabilities": excluded_capabilities,
        "note": "scope is limited to approved capabilities and observed write affordances",
    }


def _evidence(analysis, required, entities, write_entities):
    identifiers = set()
    for capability in analysis.get("capabilities") or []:
        if capability["id"] in required:
            identifiers.update(capability.get("evidence") or [])
    for entity in write_entities:
        identifiers.update(entity.get("evidence") or [])
    if not identifiers:
        for entity in entities[:2]:
            identifiers.update(entity.get("evidence") or [])
    return sorted(identifiers)


def _reversal(architecture, required, approved):
    conditions = []
    if architecture == "full_stack":
        for capability_id in required:
            assumption_id = (approved.get(capability_id) or {}).get("assumption_id")
            if assumption_id:
                condition = f"assumption {assumption_id} is withdrawn"
                if condition not in conditions:
                    conditions.append(condition)
    else:
        conditions.append("an evidence-backed write affordance is observed on re-inspection")
    conditions.append("the plan is re-inspected and the cited evidence no longer exists")
    return conditions
