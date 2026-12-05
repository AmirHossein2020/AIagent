"""The contract lifecycle: six gated stages over one artefact directory.

The approved design (TARGET §D.4) defines exactly six stages:

    Draft → Validation → Preview → Approval → Finalization → Generation

Each stage is a gate, not a convention: it has an entry condition, an artefact it
produces, and a deterministic code it fails with. There is no seventh stage in the
design; the brief that authorised this phase says "seven-state", so the discrepancy
is reported rather than filled with an invented name. Sealing is an action inside
Finalization, not a state of its own.

**The state is derived, never read from a field.** A caller cannot set
``lifecycle.state`` in JSON, because no such field exists: :func:`derive_state`
recomputes where the artefact directory actually stands from what is on disk and
whether each artefact still matches its hashes. A hand-edited contract with a
"state" key added is refused by the contract validator as an unknown key.

**Nothing here rewrites a payload.** Finalization verifies and seals; generation
reads the seal. If anything must change, the run returns to Draft and the new
payload needs new approvals. There is no "regenerate in place after approval".
"""

import json
from dataclasses import dataclass

from fullstack import approvals as approval_module
from fullstack import contract as contract_module
from fullstack import operations as operations_module
from fullstack import results as result_codes

DRAFT = "draft"
VALIDATION = "validation"
PREVIEW = "preview"
APPROVAL = "approval"
FINALIZATION = "finalization"
GENERATION = "generation"

STATES = (DRAFT, VALIDATION, PREVIEW, APPROVAL, FINALIZATION, GENERATION)

# The only legal forward moves, in order. Skipping a stage is not a transition.
TRANSITIONS = {
    DRAFT: VALIDATION,
    VALIDATION: PREVIEW,
    PREVIEW: APPROVAL,
    APPROVAL: FINALIZATION,
    FINALIZATION: GENERATION,
}

STAGE_NUMBER = {state: index + 1 for index, state in enumerate(STATES)}


class LifecycleError(ValueError):
    """A transition that the lifecycle does not permit."""

    def __init__(self, current, target):
        self.current = current
        self.target = target
        super().__init__(f"{current!r} may not advance to {target!r}")


@dataclass(frozen=True)
class Lifecycle:
    """A lifecycle position. Constructed only by the transition functions."""

    state: str

    def __post_init__(self):
        if self.state not in STATES:
            raise LifecycleError(self.state, "(unknown state)")

    @classmethod
    def start(cls):
        return cls(DRAFT)

    @property
    def number(self):
        return STAGE_NUMBER[self.state]

    def next_state(self):
        return TRANSITIONS.get(self.state)

    def can_advance(self, target):
        return TRANSITIONS.get(self.state) == target

    def advance(self, target):
        """Return the next position, or raise ``LifecycleError``."""
        if not self.can_advance(target):
            raise LifecycleError(self.state, target)
        return Lifecycle(target)

    def to_dict(self):
        return {"state": self.state, "stage": self.number, "next": self.next_state()}


def transition(current, target):
    """Validate one transition as a result, without changing anything."""
    if current not in STATES:
        return result_codes.refused(
            result_codes.LIFECYCLE_INVALID,
            f"unknown lifecycle state {current!r}",
        )
    if target not in STATES:
        return result_codes.refused(
            result_codes.LIFECYCLE_INVALID,
            f"unknown lifecycle state {target!r}",
        )
    if TRANSITIONS.get(current) == target:
        return result_codes.ok(f"{current} may advance to {target}", **{"from": current, "to": target})
    return result_codes.refused(
        result_codes.LIFECYCLE_INVALID,
        f"{current!r} may not advance to {target!r}; the lifecycle only permits "
        f"{current!r} → {TRANSITIONS.get(current)!r}",
        [result_codes.issue("$.lifecycle", "lifecycle.transition", f"{current} → {target}")],
        **{"from": current, "to": target},
    )


def derive_state(audit_dir, plan=None):
    """Where the artefact directory actually stands, recomputed from its contents.

    The furthest state whose artefacts are present *and still match their hashes*:

    1. no readable contract → ``None`` (nothing has been drafted)
    2. contract that does not validate → ``draft``
    3. valid contract, no matching hashes sidecar → ``draft``
    4. matching hashes → ``validation``
    5. approval requests rendered → ``preview``
    6. at least one valid approval bound to this payload → ``approval``
    7. a seal that matches the payload → ``finalization``

    ``generation`` is never derived: it is a request the generator makes once, and
    :func:`begin_generation` is what validates it.
    """
    contract = contract_module.read_contract(audit_dir)
    if contract is None:
        return None, result_codes.refused(
            result_codes.SCHEMA_INVALID, "no contract has been drafted in this directory"
        )

    validation = contract_module.validate_contract(
        contract, plan, evidence=_evidence_document(audit_dir, contract)
    )
    hashes = contract_module.read_json(audit_dir, contract_module.HASHES_FILE)
    if not validation.ok or not isinstance(hashes, dict):
        return DRAFT, validation if not validation.ok else result_codes.ok("drafted, not yet validated")

    if not _hashes_match(contract, hashes):
        return DRAFT, result_codes.refused(
            result_codes.STALE_PLAN,
            "the hashes sidecar does not match the payload on disk",
        )

    requests = contract_module.read_json(audit_dir, contract_module.REQUESTS_FILE)
    if not isinstance(requests, dict):
        return VALIDATION, result_codes.ok("validated; no approval request has been rendered")

    records = contract_module.read_json(audit_dir, contract_module.APPROVALS_FILE)
    records = (records or {}).get("approvals") if isinstance(records, dict) else None
    checked = approval_module.validate_approvals(
        contract, records or (), evidence=_evidence_document(audit_dir, contract)
    )
    if not checked.result.ok:
        return PREVIEW, checked.result

    seal = contract_module.read_json(audit_dir, contract_module.SEALED_FILE)
    if isinstance(seal, dict) and seal.get("payload_sha256") == contract_module.payload_hash(contract):
        if str(contract.get("contract_version")) != "1.0":
            document = operations_module.read_evidence(audit_dir) or operations_module.empty_document(contract)
            if seal.get("operations_sha256") != operations_module.document_hash(document):
                return APPROVAL, result_codes.refused(
                    result_codes.STALE_PLAN,
                    "the evidence sidecar changed after sealing; the seal is no longer final",
                )
            if seal.get("approvals_sha256") != approval_module.approvals_sha256(records or ()):
                return APPROVAL, result_codes.refused(
                    result_codes.STALE_PLAN,
                    "the approval set changed after sealing; the seal is no longer final",
                )
        return FINALIZATION, result_codes.ok("finalized and sealed")

    return APPROVAL, result_codes.ok("approvals are bound to this payload")


def _hashes_match(contract, hashes):
    expected = contract_module.hashes_of(contract)
    for key, value in expected.items():
        if str(hashes.get(key) or "") != str(value):
            return False
    return True


def _evidence_document(audit_dir, contract):
    """The evidence sidecar to validate against, or ``None`` for a 1.0 contract."""
    if str((contract or {}).get("contract_version")) == "1.0":
        return None
    return operations_module.read_evidence(audit_dir) or operations_module.empty_document(contract)


# ------------------------------------------------------------------- stages
def validate(audit_dir, plan=None):
    """Stage 2: validate the payload and write its hashes sidecar."""
    contract = contract_module.read_contract(audit_dir)
    if contract is None:
        return result_codes.blocked(result_codes.SCHEMA_INVALID, "there is no contract to validate")
    result = contract_module.validate_contract(contract, plan, evidence=_evidence_document(audit_dir, contract))
    if not result.ok:
        return result
    hashes = contract_module.hashes_of(contract)
    contract_module.write_contract(audit_dir, contract, hashes)
    return result_codes.ok("the contract validated; hashes written", hashes=hashes)


def render_preview(audit_dir, plan=None):
    """Stage 3: write ``approval_requests.json``. Read-only with respect to the payload."""
    contract = contract_module.read_contract(audit_dir)
    if contract is None:
        return result_codes.blocked(result_codes.SCHEMA_INVALID, "there is no contract to preview")
    result = contract_module.validate_contract(contract, plan, evidence=_evidence_document(audit_dir, contract))
    if not result.ok:
        return result
    records = contract_module.read_json(audit_dir, contract_module.APPROVALS_FILE)
    records = (records or {}).get("approvals") if isinstance(records, dict) else ()
    document = approval_module.approval_requests(contract, records or ())
    target = _write_json(audit_dir, contract_module.REQUESTS_FILE, document)
    return result_codes.ok("approval requests rendered", path=str(target))


def record_approvals(audit_dir, records, plan=None):
    """Stage 4: validate and store approvals. Never approves anything itself."""
    contract = contract_module.read_contract(audit_dir)
    if contract is None:
        return result_codes.blocked(result_codes.SCHEMA_INVALID, "there is no contract to approve")
    evidence = _evidence_document(audit_dir, contract)
    validation = contract_module.validate_contract(contract, plan, evidence=evidence)
    if not validation.ok:
        return validation
    checked = approval_module.validate_approvals(contract, records, evidence=evidence)
    if not checked.result.ok:
        return checked.result
    document = {"approval_version": approval_module.APPROVAL_VERSION, "approvals": checked.approvals}
    target = _write_json(audit_dir, contract_module.APPROVALS_FILE, document)
    return result_codes.ok("approvals recorded", path=str(target), approvals=len(checked.approvals))


def finalize(audit_dir, plan=None):
    """Stage 5: verify coverage and hashes, then seal. Never rewrites the payload."""
    contract = contract_module.read_contract(audit_dir)
    if contract is None:
        return result_codes.blocked(result_codes.SCHEMA_INVALID, "there is no contract to finalize")
    validation = contract_module.validate_contract(
        contract, plan, evidence=_evidence_document(audit_dir, contract)
    )
    if not validation.ok:
        return validation

    stored = contract_module.read_json(audit_dir, contract_module.HASHES_FILE)
    if not isinstance(stored, dict):
        return result_codes.refused(
            result_codes.STALE_PLAN,
            "the contract has never been validated, so there is nothing to seal",
        )
    if not _hashes_match(contract, stored):
        return result_codes.refused(
            result_codes.STALE_PLAN,
            "the payload changed after validation; re-validate and re-approve",
        )

    records = contract_module.read_json(audit_dir, contract_module.APPROVALS_FILE)
    records = (records or {}).get("approvals") if isinstance(records, dict) else ()
    evidence = None
    if str(contract.get("contract_version")) != "1.0":
        evidence = operations_module.read_evidence(audit_dir) or operations_module.empty_document(contract)
        checked_evidence = operations_module.validate_evidence(contract, evidence)
        if not checked_evidence.ok:
            return checked_evidence
    checked = approval_module.validate_approvals(contract, records or (), evidence=evidence)
    if not checked.result.ok:
        return checked.result

    gaps = approval_module.coverage_gaps(contract, checked.approvals, evidence)
    if gaps["resources"] or gaps["workflows"]:
        issues = [
            result_codes.issue("$.resources", "approval.resource_uncovered", identifier)
            for identifier in gaps["resources"]
        ] + [
            result_codes.issue("$.workflows", "approval.workflow_uncovered", identifier)
            for identifier in gaps["workflows"]
        ]
        return result_codes.blocked(
            result_codes.MISSING_APPROVED_SCHEMA,
            "a resource or workflow in scope has no covering approval",
            issues,
            uncovered=gaps,
        )
    if gaps.get("unapproved_operations"):
        return result_codes.blocked(
            result_codes.APPROVAL_REJECTED,
            "a confirmed operation is not named by any approval: being established is not being "
            "authorised, so it must be listed in an approval's operation_ids",
            [
                result_codes.issue("$.resources", "approval.operation_unapproved", operation)
                for operation in gaps["unapproved_operations"]
            ],
            uncovered=gaps,
        )
    if gaps["integrations"]:
        return result_codes.blocked(
            result_codes.MISSING_INTEGRATION,
            "an external service is declared but no integration approval covers it",
        )
    if gaps["operations"]:
        return result_codes.blocked(
            result_codes.APPROVAL_REJECTED,
            "a destructive operation is declared but no destructive approval names it",
            [
                result_codes.issue("$.resources", "approval.destructive_uncovered", operation)
                for operation in gaps["operations"]
            ],
        )
    if gaps.get("unconfirmed_operations"):
        return result_codes.blocked(
            result_codes.APPROVAL_REJECTED,
            "a write operation is declared but no confirmed observation establishes it; a form, a "
            "button or a route is an affordance, not an operation",
            [
                result_codes.issue("$.resources", "approval.operation_unconfirmed", operation)
                for operation in gaps["unconfirmed_operations"]
            ],
            uncovered=gaps,
        )
    if gaps.get("unpinned_operations"):
        return result_codes.blocked(
            result_codes.APPROVAL_REJECTED,
            "a write operation is not pinned to its confirmation record by any approval",
            [
                result_codes.issue("$.resources", "approval.operation_unpinned", operation)
                for operation in gaps["unpinned_operations"]
            ],
            uncovered=gaps,
        )

    seal = {
        "seal_version": "1.1",
        "payload_sha256": contract_module.payload_hash(contract),
        "plan_sha256": str(((contract.get("identity") or {}).get("plan_sha256")) or ""),
        "section_hashes": contract_module.section_hashes(contract),
        "approval_ids": sorted(str(record.get("approval_id")) for record in checked.approvals),
        # The seal binds the exact approved content, not merely a list of ids.
        "approvals_sha256": approval_module.approvals_sha256(checked.approvals),
        "operations_sha256": operations_module.document_hash(evidence) if evidence is not None else "",
    }
    target = _write_json(audit_dir, contract_module.SEALED_FILE, seal)
    return result_codes.ok("finalized and sealed", path=str(target), seal=seal)


def begin_generation(audit_dir, plan=None):
    """Stage 6: the only way into generation. Requires a matching seal."""
    contract = contract_module.read_contract(audit_dir)
    if contract is None:
        return result_codes.refused(result_codes.LIFECYCLE_INVALID, "there is no contract to generate from")
    # A seal that exists but does not describe this payload is evidence of
    # tampering, which is a different repair from "never finalized".
    seal = contract_module.read_json(audit_dir, contract_module.SEALED_FILE)
    if isinstance(seal, dict) and seal.get("payload_sha256") != contract_module.payload_hash(contract):
        return result_codes.refused(
            result_codes.STALE_PLAN, "the seal names a payload that is not the payload on disk"
        )
    seal = seal or {}
    # The seal binds the approval set and the evidence sidecar, so adding,
    # removing or editing either after finalization is detected here, before the
    # derived state is consulted (a tampered seal is not a missing stage).
    if seal and str(contract.get("contract_version")) != "1.0":
        document = operations_module.read_evidence(audit_dir) or operations_module.empty_document(contract)
        if seal.get("operations_sha256") != operations_module.document_hash(document):
            return result_codes.refused(
                result_codes.STALE_PLAN,
                "the evidence sidecar is not the one that was sealed",
            )
        record_set = contract_module.read_json(audit_dir, contract_module.APPROVALS_FILE)
        record_set = (record_set or {}).get("approvals") if isinstance(record_set, dict) else ()
        if seal.get("approvals_sha256") != approval_module.approvals_sha256(record_set or ()):
            return result_codes.refused(
                result_codes.STALE_PLAN,
                "the approval set is not the one that was sealed",
            )
    state, _ = derive_state(audit_dir, plan)
    if state != FINALIZATION:
        return result_codes.refused(
            result_codes.LIFECYCLE_INVALID,
            f"generation requires a finalized contract; the directory stands at {state or 'nothing'}",
            [result_codes.issue("$.lifecycle", "lifecycle.not_finalized", state or "absent")],
            state=state or "",
        )
    stored = contract_module.read_json(audit_dir, contract_module.HASHES_FILE) or {}
    if not _hashes_match(contract, stored):
        return result_codes.refused(
            result_codes.STALE_PLAN, "the hashes sidecar no longer matches the payload"
        )
    return result_codes.ok(
        "the sealed payload is the only input to generation",
        payload_sha256=seal["payload_sha256"],
        approval_ids=list(seal.get("approval_ids") or []),
    )


def _write_json(audit_dir, name, document):
    from site_pipeline.artifacts import assert_target

    target = assert_target(audit_dir, name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target
