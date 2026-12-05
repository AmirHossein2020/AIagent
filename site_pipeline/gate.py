"""The generation gate: the only place that decides whether a run may generate.

``site_semantics.architecture.generation_gate`` answers "did the decision allow
generation at all". This module answers the pipeline's additional questions, in
a fixed order, and never falls back:

1. the decision on disk must still validate against its own analysis and plan
   (a forged blocked decision with a route is refused, not executed);
2. every supplied approval must still bind to this plan and stay within the
   capabilities/resources it was written for;
3. the decision state must allow generation (blocked and provisional do not);
4. **B2.2 scope lock:** ``full_stack_website`` is refused outright;
5. scope resources must be owned by a required capability.

Step 4 is checked before step 5 on purpose: a full-stack request is refused for
the reason that matters in this phase, not for a downstream symptom.
"""

from dataclasses import dataclass, field

from site_semantics import architecture as architecture_module
from site_semantics import signals as catalogue
from site_semantics.validator import validate_decision

from site_pipeline import approval as approval_module
from site_pipeline.result import BLOCKED, REFUSED


@dataclass
class GateResult:
    allowed: bool
    status: str = ""
    code: str = ""
    message: str = ""
    route: str = ""
    architecture: str = ""
    decision_state: str = ""
    details: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.allowed

    def to_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "status": self.status,
            "code": self.code,
            "message": self.message,
            "route": self.route,
            "architecture": self.architecture,
            "decision_state": self.decision_state,
            "details": self.details,
        }


def unowned_scope_resources(decision, required):
    """Scope entries that no required capability owns.

    An entity-derived name (``cap.inventory_management`` owns no resource, but
    an observed authoring form names one) is a hint about what was written, not
    an authorisation. It is refused here rather than generating a table nothing
    approved.
    """
    owned = set()
    for capability_id in required or ():
        owned.update(catalogue.resources_for(capability_id))
    scope = set(((decision or {}).get("backend_scope") or {}).get("resources") or [])
    return sorted(scope - owned)


def _refuse(code, message, decision, details=None):
    return GateResult(
        allowed=False,
        status=REFUSED,
        code=code,
        message=message,
        architecture=str((decision or {}).get("architecture") or ""),
        decision_state=str((decision or {}).get("decision_state") or ""),
        details=dict(details or {}),
    )


def _block(code, message, decision, details=None):
    return GateResult(
        allowed=False,
        status=BLOCKED,
        code=code,
        message=message,
        architecture=str((decision or {}).get("architecture") or ""),
        decision_state=str((decision or {}).get("decision_state") or ""),
        details=dict(details or {}),
    )


def authorize(decision, analysis, plan, ledger=None, *, acknowledge_demo=False):
    """Whether this decision may start generation, and at which route."""
    report = validate_decision(decision, analysis, plan)
    if not report.ok:
        return _refuse(
            "refused.decision_invalid",
            "the architecture decision does not validate: "
            + "; ".join(f"{issue.code}: {issue.message}" for issue in report.errors[:3]),
            decision,
            {"issues": [issue.to_dict() for issue in report.errors[:10]]},
        )

    rejected = approval_module.rejected(ledger)
    if rejected:
        return _block(
            "blocked.approval_rejected",
            "an approval entry was rejected and authorises nothing: " + rejected[0],
            decision,
            {"rejected_approvals": rejected},
        )

    gate = architecture_module.generation_gate(decision, acknowledge_demo=acknowledge_demo)
    if not gate["allowed"]:
        state = gate["decision_state"]
        if state == "needs_user_input":
            return _block(
                "blocked.needs_user_input",
                gate["reasons"][0] if gate["reasons"] else "the decision is blocked",
                decision,
                {
                    "blocking_reason": decision.get("blocking_reason", ""),
                    "unresolved_requirements": list(decision.get("unresolved_requirements") or []),
                    "generation_conditions": list(decision.get("generation_conditions") or []),
                },
            )
        if state == "provisional":
            return _block(
                "blocked.provisional_unacknowledged",
                gate["reasons"][0] if gate["reasons"] else "the demo was not acknowledged",
                decision,
                {"generation_conditions": list(decision.get("generation_conditions") or [])},
            )
        return _refuse(
            "refused.unknown_route", "the decision exposes no executable generation route", decision
        )

    route = gate["route"]
    if decision.get("architecture") == "full_stack" or route == "full_stack_website":
        return _refuse(
            "refused.full_stack_not_enabled",
            "full-stack generation is disabled in B2.2: this decision requires a backend "
            "(models, serializers, views, migrations, authentication or a database schema), "
            "which this phase never generates",
            decision,
            {
                "required_capabilities": list(decision.get("required_capabilities") or []),
                "backend_scope": decision.get("backend_scope") or {},
            },
        )

    if route != "static_reconstruction":
        return _refuse(
            "refused.route_architecture_mismatch",
            f"route {route!r} does not match architecture {decision.get('architecture')!r}",
            decision,
        )

    unowned = unowned_scope_resources(decision, decision.get("required_capabilities") or ())
    if unowned:
        return _refuse(
            "refused.capability_without_resources",
            "resource(s) "
            + ", ".join(unowned)
            + " are in the declared scope but no required capability owns them; an entity "
            "name is not an authorisation",
            decision,
            {
                "unowned_resources": unowned,
                "required_capabilities": list(decision.get("required_capabilities") or []),
            },
        )

    scope = decision.get("backend_scope") or {}
    if scope.get("resources") or scope.get("write_operations"):
        return _refuse(
            "refused.scope_mismatch",
            "a static reconstruction cannot carry database resources or write operations",
            decision,
            {"backend_scope": scope},
        )

    return GateResult(
        allowed=True,
        status="ok",
        code="",
        route=route,
        architecture=str(decision.get("architecture") or ""),
        decision_state=str(decision.get("decision_state") or ""),
        details={"demo": bool(gate.get("demo"))},
    )


__all__ = ["GateResult", "authorize", "unowned_scope_resources"]
