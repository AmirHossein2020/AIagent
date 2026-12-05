"""Pipeline-facing routing for Full-Stack generation.

The static pipeline (``site_pipeline``) decides an architecture from inspection
and refuses ``full_stack`` because it has no sealed contract to generate from.
That refusal is not weakened here: this module does not make a full-stack
decision generatable, it only lets a caller that *already holds* a sealed
contract route to the generator, and refuses everything else.

That is the whole integration boundary for B2.3.4. Producing the sealed contract
from a URL is the contract pipeline's job (B2.3.x), which the website pipeline
does not run; pretending otherwise here would mean generating from an unapproved
plan, which is exactly the gate's purpose.
"""

from pathlib import Path

from fullstack import contract as contract_module
from fullstack import results as result_codes
from fullstack.generation.generate import generate


def route_architecture(decision):
    """``full_stack`` only when the decision says so; anything else is a mismatch."""
    architecture = str((decision or {}).get("architecture") or "")
    if architecture != "full_stack":
        return result_codes.refused(
            "refused.route_architecture_mismatch",
            f"architecture {architecture!r} is not a full-stack decision",
            [result_codes.issue("$.architecture", "route.architecture", architecture or "absent")],
        )
    return result_codes.ok("the decision selects full-stack generation", architecture=architecture)


def generate_for_decision(decision, audit_dir, target, plan=None):
    """Route a decision to generation, but only through a sealed contract."""
    routed = route_architecture(decision)
    if not routed.ok:
        return routed
    if audit_dir is None or contract_module.read_contract(Path(audit_dir)) is None:
        return result_codes.blocked(
            result_codes.MISSING_APPROVED_SCHEMA,
            "a full-stack decision can only be generated from a sealed ApplicationContract; "
            "the decision alone is not a specification",
        )
    return generate(audit_dir, target, plan)


__all__ = ["generate_for_decision", "route_architecture"]
