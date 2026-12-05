"""The URL-driven seam: URL → contract → explicit approval → sealed generation.

This is the only function that joins the two halves of the system, and it joins
them in the order the design fixed:

1. :func:`fullstack.intake.draft` inspects, drafts and renders approval requests;
   it never records an approval.
2. A caller with owner authority supplies approval records; they are validated by
   the existing approval API (:func:`fullstack.lifecycle.record_approvals`).
3. Finalization verifies coverage and hashes and writes the seal.
4. :func:`fullstack.generation.generate` re-verifies the seal and publishes.

No step is optional and no step is retried with weaker rules: a missing approval
returns ``blocked.missing_approved_schema`` with the requests to review, not a
generated application.
"""

from pathlib import Path

from fullstack import contract as contract_module
from fullstack import intake as intake_module
from fullstack import lifecycle
from fullstack import results as result_codes


def url_to_application(
    url=None,
    audit_dir=None,
    target=None,
    *,
    plan_path=None,
    approvals_path=None,
    facts=None,
    observations=None,
    owner_approvals=None,
    log=None,
):
    """Run the whole URL-driven path, or stop at the stage that is not satisfied."""
    audit = Path(audit_dir or ".").resolve()
    drafted = intake_module.draft(
        url,
        audit,
        plan_path=plan_path,
        approvals_path=approvals_path,
        facts=facts,
        operations=observations,
        log=log,
    )
    if not drafted.ok:
        return drafted.result

    if not owner_approvals:
        requests = drafted.requests or []
        return result_codes.blocked(
            result_codes.MISSING_APPROVED_SCHEMA,
            "the contract is drafted and validated; an explicit owner approval is required before "
            "anything is finalized or generated",
            [
                result_codes.issue(
                    f"$.approvals[{position}].{request.get('type', 'scope')}",
                    "approval.required",
                    request.get("question") or "an approval is required",
                )
                for position, request in enumerate(requests)
            ],
            audit_dir=str(audit),
            state=drafted.state,
            requests=requests,
            operations=contract_module.contract_operations(drafted.contract),
        )

    recorded = lifecycle.record_approvals(audit, owner_approvals)
    if not recorded.ok:
        return recorded
    sealed = lifecycle.finalize(audit)
    if not sealed.ok:
        return sealed
    if target is None:
        return result_codes.ok(
            "the contract is approved, sealed and ready to generate",
            audit_dir=str(audit),
            seal=sealed.details.get("seal") or {},
        )

    from fullstack.generation import generate

    return generate(audit, target)


__all__ = ["url_to_application"]
