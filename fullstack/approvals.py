"""Approval records that bind an owner's explicit decision to one payload.

An approval is evidence of a human decision, not a permission flag. It is only
usable when it:

* was written by a person (``approved_by``), at a stated time, with an explicit
  approval, and names the site it applies to — the rules
  :mod:`site_semantics.assumptions` already enforces for the static pipeline;
* names the **plan** it was written for (``plan_sha256``) and the **payload** it
  approved (``payload_sha256``), so it cannot be replayed on another
  reconstruction or on a later edit of the same one;
* names the section hashes it covers, and each of those still matches the
  recomputed section;
* lists exactly which resources, workflows, capabilities and operations it
  covers, so approving a cart cannot authorise payments, and a ``delete`` cannot
  ride along inside a schema approval.

There is no ``approved: true`` shortcut. A record with an unknown key is rejected
rather than partly trusted, and a destructive approval without explicit
``operation_ids`` is rejected rather than assumed to mean "everything".

Two rules from the design are enforced here because they are approval *scope*
questions rather than contract questions:

* a workflow whose transition carries ``defaulted: true`` cannot be approved —
  the default is the application's business decision, and no owner has made it;
* a ``delete`` operation exists only when a ``destructive`` approval names it.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime

from site_semantics.assumptions import normalise_site, source_identities

from fullstack import contract as contract_module
from fullstack import results as result_codes

APPROVAL_VERSION = "2.1"
# 2.0 records remain readable; they simply cannot pin confirmation evidence.
SUPPORTED_VERSIONS = ("2.0", APPROVAL_VERSION)
OPERATION_CONFIRMATIONS_FIELD = "operation_confirmations"

ID_LIST_FIELDS = (
    "capability_ids",
    "resource_ids",
    "workflow_ids",
    "field_paths",
    "operation_ids",
)

REQUIRED_FIELDS = (
    "approval_version",
    "approval_id",
    "type",
    "statement",
    "scope",
    "site",
    "approved_by",
    "approved_at",
    "explicit_approval",
    "plan_sha256",
    "payload_sha256",
    "subject_hashes",
) + ID_LIST_FIELDS

# 2.1 adds the pin from an approval to the confirmation records it authorises.
REQUIRED_FIELDS_21 = REQUIRED_FIELDS + (OPERATION_CONFIRMATIONS_FIELD,)

# A destructive approval that names no operation authorises nothing; a schema
# approval that names no resource covers nothing (it is rejected as empty scope,
# because otherwise a reviewer believes something was approved).
SCOPED_TYPES = ("schema", "workflow", "destructive", "sensitive_data")
DESTRUCTIVE_OPS = ("delete",)


@dataclass
class ApprovalValidation:
    """The outcome of validating one approval set against a contract."""

    result: object
    approvals: list = field(default_factory=list)
    rejected: list = field(default_factory=list)


def _parse_time(value):
    text = str(value or "").strip()
    if not text:
        raise ValueError("an approval needs an approval timestamp")
    candidate = text.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(candidate)
    except ValueError as error:
        raise ValueError(f"approval timestamp {text!r} is not an ISO-8601 date-time") from error


def _canonical_approvals(records):
    """Approvals in a stable order, so two runs produce the same report."""
    return sorted(
        (record for record in records or () if isinstance(record, dict)),
        key=lambda record: (str(record.get("type") or ""), str(record.get("approval_id") or "")),
    )


def _validate_one(record, position):
    """Structural validation of one record; raises ``ValueError`` on any defect."""
    label = str((record or {}).get("approval_id") or f"approval {position}")
    if not isinstance(record, dict):
        raise ValueError(f"approval {position} is not an object")
    version = record.get("approval_version")
    if version not in SUPPORTED_VERSIONS:
        raise ValueError(f"{label}: unsupported approval_version {version!r}")
    required = REQUIRED_FIELDS_21 if version == "2.1" else REQUIRED_FIELDS
    unknown = sorted(set(record) - set(required))
    if unknown:
        raise ValueError(f"{label}: unknown key(s) {', '.join(unknown)}")
    missing = [name for name in required if name not in record]
    if missing:
        raise ValueError(f"{label}: missing {', '.join(missing)}")
    if not str(record.get("approval_id") or "").strip():
        raise ValueError(f"{label}: an approval needs an id")
    if record.get("type") not in contract_module.APPROVAL_TYPES:
        raise ValueError(f"{label}: approval type {record.get('type')!r} is unknown")
    if len(str(record.get("statement") or "").strip()) < 12:
        raise ValueError(f"{label}: the statement must be the exact approved sentence")
    if not str(record.get("scope") or "").strip():
        raise ValueError(f"{label}: the scope must be stated")
    if not str(record.get("site") or "").strip():
        raise ValueError(f"{label}: the approval must name the site it is bound to")
    if not str(record.get("approved_by") or "").strip():
        raise ValueError(f"{label}: approval provenance is missing")
    _parse_time(record.get("approved_at"))
    if record.get("explicit_approval") is not True:
        raise ValueError(f"{label}: explicit approval was not recorded")
    # ``plan_sha256`` is checked for *format* only when it is present: an empty one
    # is the dedicated ``failed.plan_hash_missing`` condition, not a malformed
    # record, and collapsing the two would hide which repair is needed.
    if record.get("plan_sha256") and not contract_module.is_hash(record.get("plan_sha256")):
        raise ValueError(f"{label}: plan_sha256 must be 64 lowercase hex characters")
    if not contract_module.is_hash(record.get("payload_sha256")):
        raise ValueError(f"{label}: payload_sha256 must be 64 lowercase hex characters")
    subject = record.get("subject_hashes")
    if not isinstance(subject, dict):
        raise ValueError(f"{label}: subject_hashes must be an object")
    for key, value in sorted(subject.items()):
        if key not in contract_module.SECTION_KEYS:
            raise ValueError(f"{label}: unknown subject hash {key!r}")
        if not contract_module.is_hash(value):
            raise ValueError(f"{label}: subject hash {key} must be 64 lowercase hex characters")
    for key in ID_LIST_FIELDS:
        value = record.get(key)
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ValueError(f"{label}: {key} must be a list of strings")
        if len(set(value)) != len(value):
            raise ValueError(f"{label}: {key} lists an entry twice")
    if record.get("type") in SCOPED_TYPES:
        covering = record.get("resource_ids") or record.get("workflow_ids") or record.get("operation_ids")
        if not covering:
            raise ValueError(
                f"{label}: a {record['type']} approval must name what it covers; an empty scope approves nothing"
            )
    if record.get("type") == "destructive" and not record.get("operation_ids"):
        raise ValueError(
            f"{label}: a destructive approval must name the exact operation_ids it authorises"
        )
    if version == "2.1":
        pins = record.get(OPERATION_CONFIRMATIONS_FIELD)
        if not isinstance(pins, dict):
            raise ValueError(f"{label}: {OPERATION_CONFIRMATIONS_FIELD} must be an object")
        for operation, digest in sorted(pins.items()):
            if not isinstance(operation, str) or "." not in operation:
                raise ValueError(
                    f"{label}: {OPERATION_CONFIRMATIONS_FIELD} key {operation!r} is not an operation id"
                )
            if not contract_module.is_hash(digest):
                raise ValueError(
                    f"{label}: the confirmation for {operation!r} must be 64 lowercase hex characters"
                )
        if record.get("type") == "destructive":
            for operation in record.get("operation_ids") or ():
                if operation not in pins:
                    raise ValueError(
                        f"{label}: destructive operation {operation!r} is not pinned to its "
                        "confirmation record"
                    )
    return record


def _plan_hash_of(contract):
    return str(((contract or {}).get("identity") or {}).get("plan_sha256") or "")


def validate_approvals(contract, records, plan_sha256=None, evidence=None):
    """Validate an approval set against a contract.

    The result code is exactly one of the reserved codes when the set cannot
    authorise generation, so a caller can branch on it:

    * ``failed.plan_hash_missing`` — a record carries no plan hash at all
    * ``blocked.plan_hash_required`` — the set exists but binds to no plan (or to
      a different plan), so it authorises nothing here
    * ``refused.stale_plan`` — an approval binds to this plan but to an older
      payload, or to a section hash the payload no longer produces
    * ``blocked.approval_rejected`` — malformed, duplicated, or wider than the
      contract, or covering a defaulted transition
    """
    current_plan = str(plan_sha256 or _plan_hash_of(contract))
    current_payload = contract_module.payload_hash(contract) if isinstance(contract, dict) else ""
    sections = contract_module.section_hashes(contract) if isinstance(contract, dict) else {}

    records = list(records or ())
    if not records:
        return ApprovalValidation(
            result_codes.blocked(
                result_codes.PLAN_HASH_REQUIRED,
                "no approval record is present, so nothing is bound to this plan",
            ),
            [],
            ["no approval records"],
        )

    # 1. structural validation, then duplication
    seen_ids = set()
    valid = []
    rejected = []
    for position, record in enumerate(records):
        try:
            _validate_one(record, position)
        except ValueError as error:
            rejected.append(str(error))
            continue
        identifier = str(record["approval_id"])
        if identifier in seen_ids:
            rejected.append(f"{identifier}: duplicate approval id")
            continue
        seen_ids.add(identifier)
        valid.append(record)

    if rejected:
        return ApprovalValidation(
            result_codes.blocked(
                result_codes.APPROVAL_REJECTED,
                "the approval set contains records that cannot be used",
                [result_codes.issue(f"$.approvals[{position}]", "approval.rejected", text) for position, text in enumerate(sorted(rejected))],
                rejected=sorted(rejected),
            ),
            valid,
            sorted(rejected),
        )

    # 2. every approval must name the plan it was written for
    missing = [record["approval_id"] for record in valid if not str(record.get("plan_sha256") or "").strip()]
    if missing:
        return ApprovalValidation(
            result_codes.failed(
                result_codes.PLAN_HASH_MISSING,
                "an approval carries no plan_sha256, so it cannot be shown to belong to any plan",
                [result_codes.issue("$.approvals", "approval.plan_hash_missing", identifier) for identifier in sorted(missing)],
            ),
            valid,
            [],
        )

    bound = [record for record in valid if record["plan_sha256"] == current_plan]
    if not bound:
        return ApprovalValidation(
            result_codes.blocked(
                result_codes.PLAN_HASH_REQUIRED,
                "the approval set is not bound to the current plan; it authorises nothing here",
                [
                    result_codes.issue(
                        "$.approvals",
                        "approval.plan_hash_required",
                        f"{record['approval_id']} names plan {record['plan_sha256'][:12]}…, "
                        f"the current plan is {current_plan[:12]}…",
                    )
                    for record in sorted(valid, key=lambda item: item["approval_id"])
                ],
                current_plan_sha256=current_plan,
            ),
            valid,
            [],
        )

    # 3. bound to this plan, but to content that has changed since
    stale = []
    for record in bound:
        if record["payload_sha256"] != current_payload:
            stale.append(
                result_codes.issue(
                    "$.approvals",
                    "approval.payload_stale",
                    f"{record['approval_id']} approved payload {record['payload_sha256'][:12]}…, "
                    f"the payload is now {current_payload[:12]}…",
                )
            )
        for key, value in sorted((record.get("subject_hashes") or {}).items()):
            if sections.get(key) != value:
                stale.append(
                    result_codes.issue(
                        "$.approvals",
                        "approval.section_stale",
                        f"{record['approval_id']} approved {key} {value[:12]}…, the payload now gives "
                        f"{str(sections.get(key))[:12]}…",
                    )
                )
    if stale:
        return ApprovalValidation(
            result_codes.refused(
                result_codes.STALE_PLAN,
                "an approval was written for content that has since changed; it must be re-requested",
                stale,
            ),
            bound,
            [],
        )

    # 4. an approval must belong to the site this contract describes
    foreign_site = _site_issues(contract, bound)
    if foreign_site:
        return ApprovalValidation(
            result_codes.blocked(
                result_codes.APPROVAL_REJECTED,
                "an approval names a site the contract does not describe, so it was written for "
                "another reconstruction",
                foreign_site,
            ),
            bound,
            [],
        )

    # 5. scope must stay inside the contract
    scoped = _scope_issues(contract, bound)
    if scoped:
        return ApprovalValidation(
            result_codes.blocked(
                result_codes.APPROVAL_REJECTED,
                "an approval claims scope the contract does not contain",
                scoped,
            ),
            bound,
            [],
        )

    # 6. a defaulted transition cannot be covered by a workflow approval
    defaulted = _defaulted_issues(contract, bound)
    if defaulted:
        return ApprovalValidation(
            result_codes.blocked(
                result_codes.APPROVAL_REJECTED,
                "a workflow transition carrying defaulted=true cannot be approved: the default is "
                "the application's business decision and no owner has made it",
                defaulted,
            ),
            bound,
            [],
        )

    # 7. a 2.1 approval pins the exact confirmation record it authorises
    pinned = _pin_issues(contract, bound, evidence)
    if pinned is not None:
        result, issues = pinned
        return ApprovalValidation(result, bound, [])

    return ApprovalValidation(
        result_codes.ok(
            "the approval set is structurally valid and bound to this payload",
            approvals=len(bound),
            payload_sha256=current_payload,
        ),
        bound,
        [],
    )


def _pin_issues(contract, approvals, evidence):
    """Verify every 2.1 ``operation_confirmations`` pin, or ``None`` when sound.

    A pin that names no record is an approval of something that was never
    confirmed (``blocked.approval_rejected``).  A pin whose record exists but no
    longer matches the contract is stale evidence (``refused.stale_plan``).
    """
    pins = [record for record in approvals if record.get(OPERATION_CONFIRMATIONS_FIELD)]
    if not pins:
        return None
    from fullstack import operations as operations_module

    declared = set(contract_module.contract_operations(contract))
    issues = []
    stale = []
    for record in pins:
        for operation, digest in sorted((record.get(OPERATION_CONFIRMATIONS_FIELD) or {}).items()):
            if operation not in declared:
                issues.append(
                    result_codes.issue(
                        "$.approvals",
                        "approval.unknown_operation_pin",
                        f"{record['approval_id']} pins {operation!r}, which the contract does not declare",
                    )
                )
                continue
            found = operations_module.find_record(evidence, digest)
            if found is None:
                issues.append(
                    result_codes.issue(
                        "$.approvals",
                        "approval.evidence_missing",
                        f"{record['approval_id']} pins {operation!r} to a confirmation record that is "
                        "absent; being declared is not being confirmed",
                    )
                )
                continue
            if found.get("status") != "confirmed":
                issues.append(
                    result_codes.issue(
                        "$.approvals",
                        "approval.evidence_unconfirmed",
                        f"{record['approval_id']} pins {operation!r} to a {found.get('status')!r} record",
                    )
                )
                continue
            expected = contract_module.operation_subject(
                contract,
                operation,
                workflow=found.get("workflow") or None,
            )
            if found.get("operation_subject_sha256") != contract_module.subject_hash(expected):
                stale.append(
                    result_codes.issue(
                        "$.approvals",
                        "approval.evidence_stale",
                        f"{record['approval_id']} pins {operation!r} to evidence whose subject no "
                        "longer matches this contract",
                    )
                )
    if issues:
        return (
            result_codes.blocked(
                result_codes.APPROVAL_REJECTED,
                "an approval pins confirmation evidence that cannot authorise this operation",
                issues,
            ),
            issues,
        )
    if stale:
        return (
            result_codes.refused(
                result_codes.STALE_PLAN,
                "an approval pins confirmation evidence recorded for a different operation subject",
                stale,
            ),
            stale,
        )
    return None


def approvals_sha256(records):
    """Canonical digest of a complete approval set, for the seal.

    Sorted by ``approval_id`` and then by canonical text, so two runs over the same
    set produce the same value and reordering the file does not.
    """
    payload = sorted(
        (record for record in records or () if isinstance(record, dict)),
        key=lambda record: (str(record.get("approval_id") or ""), contract_module.canonical_text(record)),
    )
    return contract_module._hash_of(payload)


def _site_issues(contract, approvals):
    """Approvals whose ``site`` is not one of the contract's own identities."""
    identity = contract.get("identity") or {}
    known = source_identities({"origin": identity.get("origin"), "url": identity.get("source_url")})
    if not known:
        return []
    issues = []
    for record in approvals:
        site = normalise_site(record.get("site"))
        if site and site not in known:
            issues.append(
                result_codes.issue(
                    "$.approvals",
                    "approval.foreign_site",
                    f"{record['approval_id']} approves {site!r}, the contract describes "
                    f"{', '.join(sorted(known))}",
                )
            )
    return issues


def _scope_issues(contract, approvals):
    issues = []
    resources = {str(item.get("id")): str(item.get("name")) for item in contract.get("resources") or () if isinstance(item, dict)}
    resource_names = set(resources.values())
    workflows = {str(item.get("id")) for item in contract.get("workflows") or () if isinstance(item, dict)}
    capabilities = {
        str(capability.get("id"))
        for resource in contract.get("resources") or ()
        if isinstance(resource, dict)
        for capability in resource.get("capabilities") or ()
        if isinstance(capability, dict)
    }
    operations = set(contract_module.contract_operations(contract))
    field_paths = {
        f"{name}.{field.get('name')}"
        for name, resource in ((str(item.get("name")), item) for item in contract.get("resources") or () if isinstance(item, dict))
        for field in resource.get("fields") or ()
        if isinstance(field, dict)
    }

    for record in approvals:
        for value in record.get("resource_ids") or ():
            if value not in resources and value not in resource_names:
                issues.append(
                    result_codes.issue(
                        "$.approvals", "approval.scope_expansion", f"{record['approval_id']} names resource {value!r}, which is not in the contract"
                    )
                )
        for value in record.get("capability_ids") or ():
            if value not in capabilities:
                issues.append(
                    result_codes.issue(
                        "$.approvals", "approval.scope_expansion", f"{record['approval_id']} names capability {value!r}, which is not in the contract"
                    )
                )
        for value in record.get("workflow_ids") or ():
            if value not in workflows:
                issues.append(
                    result_codes.issue(
                        "$.approvals", "approval.scope_expansion", f"{record['approval_id']} names workflow {value!r}, which is not in the contract"
                    )
                )
        for value in record.get("operation_ids") or ():
            if value not in operations:
                issues.append(
                    result_codes.issue(
                        "$.approvals",
                        "approval.scope_expansion",
                        f"{record['approval_id']} names operation {value!r}, which the contract does not declare",
                    )
                )
        for value in record.get("field_paths") or ():
            if value not in field_paths:
                issues.append(
                    result_codes.issue(
                        "$.approvals", "approval.scope_expansion", f"{record['approval_id']} names field {value!r}, which is not in the contract"
                    )
                )
    return issues


def _defaulted_issues(contract, approvals):
    issues = []
    approved_workflows = {
        workflow_id
        for record in approvals
        if record.get("type") == "workflow"
        for workflow_id in record.get("workflow_ids") or ()
    }
    for workflow in contract.get("workflows") or ():
        if not isinstance(workflow, dict) or str(workflow.get("id")) not in approved_workflows:
            continue
        for transition in workflow.get("transitions") or ():
            if isinstance(transition, dict) and transition.get("defaulted") is True:
                issues.append(
                    result_codes.issue(
                        "$.workflows",
                        "approval.defaulted_transition",
                        f"workflow {workflow.get('id')} transition {transition.get('name')!r} carries defaulted=true",
                    )
                )
    return issues


# ----------------------------------------------------------------- coverage
def coverage_gaps(contract, approvals, evidence=None):
    """What an approval set does not cover, as a deterministic structure.

    ``resources``: resource ids with no ``schema`` approval naming them.
    ``workflows``: workflow ids with no ``workflow`` approval naming them.
    ``operations``: destructive operation ids with no ``destructive`` approval.
    ``integrations``: 1 when external services exist but no ``integration``
    approval does.
    """
    approved_resources = {
        value
        for record in approvals or ()
        if record.get("type") == "schema"
        for value in record.get("resource_ids") or ()
    }
    approved_workflows = {
        value
        for record in approvals or ()
        if record.get("type") == "workflow"
        for value in record.get("workflow_ids") or ()
    }
    approved_operations = {
        value
        for record in approvals or ()
        if record.get("type") == "destructive"
        for value in record.get("operation_ids") or ()
    }
    has_integration = any(record.get("type") == "integration" for record in approvals or ())

    resources = [
        str(resource.get("id"))
        for resource in contract.get("resources") or ()
        if isinstance(resource, dict) and str(resource.get("id")) not in approved_resources
    ]
    workflows = [
        str(workflow.get("id"))
        for workflow in contract.get("workflows") or ()
        if isinstance(workflow, dict) and str(workflow.get("id")) not in approved_workflows
    ]
    operations = [
        operation
        for operation in contract_module.contract_operations(contract)
        if operation.partition(".")[2] in DESTRUCTIVE_OPS and operation not in approved_operations
    ]
    # A confirmed write operation is not approvable by implication: it must be named
    # in an approval's operation_ids, otherwise "confirm it works" silently became
    # "allowed to change data" (rung 3 is not rung 4).
    named_operations = {
        value for record in approvals or () for value in record.get("operation_ids") or ()
    }
    unapproved_operations = [
        operation
        for operation in contract_module.contract_operations(contract)
        if operation.partition(".")[2] in ("create", "update", "delete", "transition")
        and operation not in named_operations
    ]
    services = (contract.get("integration") or {}).get("external_services") or []
    integrations = 0 if not services or has_integration else 1
    declared_write = [
        operation
        for operation in contract_module.contract_operations(contract)
        if operation.partition(".")[2] in contract_module.WRITE_VERBS
    ]
    confirmed = set()
    if evidence is not None:
        from fullstack import operations as operations_module

        confirmed = set(operations_module.confirmed_operations(evidence))
    pinned = {
        operation
        for record in approvals or ()
        if isinstance(record, dict) and isinstance(record.get("operation_confirmations"), dict)
        for operation in record["operation_confirmations"]
    }
    return {
        "resources": sorted(resources),
        "workflows": sorted(workflows),
        "operations": sorted(operations),
        "unapproved_operations": sorted(unapproved_operations),
        "integrations": integrations,
        # Rung 3: a write operation exists only when it was observed to work.
        "unconfirmed_operations": sorted(
            operation for operation in declared_write if operation not in confirmed
        ),
        # Rung 4: a 2.1 approval must pin the record it authorises.
        "unpinned_operations": sorted(
            operation for operation in declared_write if operation not in pinned
        ),
    }


def approval_requests(contract, approvals=()):
    """The preview document: what each approval type would propose.

    Read-only and deterministic: it describes the payload, it never approves it.
    """
    approvals = list(approvals or ())
    covered = coverage_gaps(contract, approvals)
    resources = [
        {
            "id": resource.get("id"),
            "name": resource.get("name"),
            "fields": [
                {"name": field.get("name"), "type": field.get("type"), "required": field.get("required")}
                for field in resource.get("fields") or ()
                if isinstance(field, dict)
            ],
            "access": dict(resource.get("access") or {}),
            "ownership": dict(resource.get("ownership") or {}),
        }
        for resource in contract.get("resources") or ()
        if isinstance(resource, dict)
    ]
    return {
        "requests_version": "1.0",
        "contract_id": contract.get("contract_id", ""),
        "plan_sha256": _plan_hash_of(contract),
        "payload_sha256": contract_module.payload_hash(contract),
        "section_hashes": contract_module.section_hashes(contract),
        "requires_approval": [
            {
                "type": "architecture",
                "question": "build a full-stack application for this reference",
                "subject_hashes": [],
            },
            {
                "type": "schema",
                "question": "these resources, fields, types and constraints",
                "resource_ids": [resource["id"] for resource in resources],
                "subject_hashes": ["schema_sha256"],
            },
            {
                "type": "authentication",
                "question": "these roles and this access model",
                "subject_hashes": ["access_sha256"],
            },
            {
                "type": "integration",
                "question": "these external services",
                "subject_hashes": ["integration_sha256"],
            },
        ],
        "resources": resources,
        "operations": contract_module.contract_operations(contract),
        "uncovered": covered,
        "note": (
            "this file proposes approvals; it does not grant them. An approval is a separate record "
            "that binds this payload_sha256 and the section hashes it covers."
        ),
    }
