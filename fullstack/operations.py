"""Rung 3 of the evidence ladder: the confirmed operation.

A form, a button, a route or a card is an affordance (rung 2).  It becomes an
*operation* only when the interaction was exercised, its response observed and its
effect read back.  This module is the only producer of that record, and the only
validator of it.

Two bindings keep the record honest without a circular dependency:

* ``operation_subject_sha256`` covers everything the operation's meaning depends
  on — site, plan, resource, its fields, the verb, and the workflow edge for a
  transition — but **not** ``capabilities``, roles or access.  Declaring the
  operation therefore cannot invalidate the evidence that justifies it; changing a
  field, the plan or the resource does.
* ``record_sha256`` covers the whole record (request, response, effects,
  environment, limits, confidence), so a post-hoc edit is detected.

There is no path that turns a caller-supplied ``"status": "confirmed"`` into a
record: the observation vocabulary is closed, the status is derived from what was
observed, and a write needs an observable effect, not a success redirect.
"""

import hashlib
import json
from datetime import datetime, timezone

from fullstack import contract as contract_module
from fullstack import results as result_codes

EVIDENCE_FILE = "app_contract.operations.json"
EVIDENCE_VERSION = "1.0"
SUBJECT_VERSION = "1.0"
OPERATION_VOCABULARY_VERSION = "1.0"

CONFIRMED = "confirmed"
PARTIAL = "partial"
REFUTED = "refuted"
UNSUPPORTED = "unsupported"
STATUSES = (CONFIRMED, PARTIAL, REFUTED, UNSUPPORTED)

ENVIRONMENTS = ("fixture", "sandbox", "live_readonly")

# Which environment may exercise which verb.  A write never runs against the live
# reference; a delete only against a disposable fixture.
ALLOWED_ENVIRONMENTS = {
    "read": ("fixture", "sandbox", "live_readonly"),
    "create": ("fixture", "sandbox"),
    "update": ("fixture", "sandbox"),
    "transition": ("fixture", "sandbox"),
    "delete": ("fixture",),
}

OBSERVATION_FIELDS = (
    "mode",
    "origin",
    "started_at",
    "request",
    "response",
    "expected_effects",
    "observed_effects",
    "auth_required",
    "confidence",
)
OBSERVATION_OPTIONAL = ("validation", "idempotency", "reversal", "limitations", "attempts")

AUTH_REQUIREMENTS = ("none", "required", "staff")


class EvidenceError(ValueError):
    """A record that may not be produced."""


# --------------------------------------------------------------- canonical form
def _canonical(node):
    return json.dumps(node, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def record_hash(record):
    """``record_sha256``: the digest of the record without its own hash."""
    payload = {key: value for key, value in (record or {}).items() if key != "record_sha256"}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def document_hash(document):
    """``operations_sha256``: the digest of the sidecar, in stable record order."""
    document = document or {}
    payload = {
        "operations_version": document.get("operations_version", EVIDENCE_VERSION),
        "plan_sha256": document.get("plan_sha256", ""),
        "records": sorted(
            (record for record in document.get("records") or () if isinstance(record, dict)),
            key=lambda record: (str(record.get("evidence_id") or ""), record_hash(record)),
        ),
    }
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def empty_document(contract):
    return {
        "operations_version": EVIDENCE_VERSION,
        "plan_sha256": str(((contract or {}).get("identity") or {}).get("plan_sha256") or ""),
        "records": [],
    }


# ------------------------------------------------------------------ recording
def _require(observation, key):
    if key not in observation:
        raise EvidenceError(f"an observation needs {key!r}")
    return observation[key]


def _check_observation(observation, operation_id, verb):
    if not isinstance(observation, dict):
        raise EvidenceError("an observation must be an object")
    unknown = sorted(set(observation) - set(OBSERVATION_FIELDS) - set(OBSERVATION_OPTIONAL))
    if unknown:
        raise EvidenceError(
            f"{operation_id}: unknown observation key(s) {', '.join(unknown)}; a record may not "
            "assert its own status"
        )
    for key in OBSERVATION_FIELDS:
        if key not in observation:
            raise EvidenceError(f"{operation_id}: the observation is missing {key!r}")
    mode = observation["mode"]
    if mode not in ENVIRONMENTS:
        raise EvidenceError(f"{operation_id}: environment {mode!r} is unknown")
    if mode not in ALLOWED_ENVIRONMENTS.get(verb, ()):
        raise EvidenceError(
            f"{operation_id}: a {verb!r} operation may not be exercised in {mode!r}; allowed: "
            f"{', '.join(ALLOWED_ENVIRONMENTS.get(verb, ()))}"
        )
    if not str(observation["origin"] or "").strip():
        raise EvidenceError(f"{operation_id}: the observation must record its origin")
    request = observation["request"]
    response = observation["response"]
    if not isinstance(request, dict) or not isinstance(response, dict):
        raise EvidenceError(f"{operation_id}: request and response must be recorded")
    if "status" not in response:
        raise EvidenceError(f"{operation_id}: the response status must be recorded")
    auth = observation["auth_required"]
    if auth not in AUTH_REQUIREMENTS:
        raise EvidenceError(f"{operation_id}: auth_required {auth!r} is unknown")
    if not 0.0 <= float(observation["confidence"]) <= 1.0:
        raise EvidenceError(f"{operation_id}: confidence must be within 0..1")
    for group in ("expected_effects", "observed_effects"):
        for effect in observation[group] or ():
            kind = effect.get("kind") if isinstance(effect, dict) else effect
            if kind not in contract_module.EFFECTS:
                raise EvidenceError(
                    f"{operation_id}: effect {kind!r} is outside the closed effect vocabulary"
                )
    if mode == "live_readonly" and verb != "read":
        raise EvidenceError(f"{operation_id}: live_readonly may only observe 'read'")


def _effect_identifiers(observation):
    return [
        item
        for item in observation.get("observed_effects") or []
        if isinstance(item, dict) and str(item.get("identifier") or "").strip()
    ]


def _derive_status(observation, verb):
    """The status is a function of what was observed, never a caller claim."""
    status = int(observation["response"]["status"])
    auth = observation["auth_required"]
    effects = observation.get("observed_effects") or []
    if auth != "none" and status in (401, 403):
        return REFUTED
    if 400 <= status < 500:
        return REFUTED
    if status >= 500:
        return REFUTED
    if status < 400:
        if effects:
            return CONFIRMED
        return PARTIAL
    return REFUTED


def record_confirmation(contract, operation_id, observation, *, workflow=None):
    """Build a confirmation record from a completed, bounded observation.

    ``workflow`` is ``{"workflow_id", "transition", "from", "to"}`` for a
    ``transition`` operation and ``None`` otherwise.  The status is derived; the
    caller cannot set it.
    """
    resource_name, _, verb = str(operation_id).partition(".")
    if verb not in contract_module.OPERATION_VERBS:
        raise EvidenceError(f"{operation_id}: verb {verb!r} is outside the closed vocabulary")
    if verb == "transition":
        if not isinstance(workflow, dict) or not str(workflow.get("transition") or "").strip():
            raise EvidenceError(
                f"{operation_id}: a transition record must name the workflow edge it exercised"
            )
    elif workflow:
        raise EvidenceError(f"{operation_id}: only a transition carries a workflow edge")

    _check_observation(observation, operation_id, verb)
    resource = None
    for candidate in contract.get("resources") or ():
        if isinstance(candidate, dict) and str(candidate.get("name")) == resource_name:
            resource = candidate
            break
    if resource is None:
        raise EvidenceError(f"{operation_id}: the resource is not declared by the contract")

    status = _derive_status(observation, verb)
    subject = contract_module.operation_subject(contract, operation_id, workflow=workflow)
    identity = contract.get("identity") or {}
    stamp = str(observation["started_at"])
    record = {
        "evidence_version": EVIDENCE_VERSION,
        "evidence_id": "ev." + hashlib.sha256(
            (operation_id + "|" + stamp + "|" + str(observation["origin"])).encode("utf-8")
        ).hexdigest()[:16],
        "operation_id": operation_id,
        "operation_verb": verb,
        "workflow": dict(workflow) if workflow else {"workflow_id": "", "transition": "", "from": "", "to": ""},
        "resource": {
            "id": str(resource.get("id") or ""),
            "name": resource_name,
            "model": str(resource.get("model") or ""),
            "identity_fields": [
                str(item.get("name"))
                for item in resource.get("fields") or ()
                if isinstance(item, dict) and item.get("name")
            ],
        },
        "operation_subject_sha256": contract_module.subject_hash(subject),
        "plan_sha256": str(identity.get("plan_sha256") or ""),
        "preconditions": {
            "authentication": observation["auth_required"],
            "ownership": str(((resource.get("ownership") or {}).get("kind")) or "none"),
            "form_sha256": str(((observation.get("request") or {}).get("form_sha256")) or ""),
        },
        "input_schema": {
            "fields": [
                {
                    "name": str(item.get("name")),
                    "type": str(item.get("type")),
                    "required": bool(item.get("required")),
                }
                for item in resource.get("fields") or ()
                if isinstance(item, dict)
            ],
            "reported": list((observation.get("request") or {}).get("fields") or []),
        },
        "expected_effects": [str(item.get("kind") if isinstance(item, dict) else item) for item in observation["expected_effects"]],
        "observed_effects": [dict(item) for item in observation["observed_effects"]],
        "evidence": [dict(item) for item in (observation.get("evidence") or [])],
        "inspection_environment": {
            "mode": observation["mode"],
            "origin": str(observation["origin"]),
            "started_at": stamp,
            "authorisation_id": str(observation.get("authorisation_id") or ""),
        },
        "attempts": int(observation.get("attempts") or 1),
        "validation": dict(observation.get("validation") or {"status": observation["response"]["status"], "errors": []}),
        "idempotency": dict(observation.get("idempotency") or {"tested": False, "second_effect": "unknown"}),
        "reversal": dict(observation.get("reversal") or {"performed": False, "result": "not_applicable"}),
        "confidence": round(float(observation["confidence"]), 4),
        "limitations": [str(item) for item in observation.get("limitations") or []],
        "status": status,
        "record_sha256": "",
    }
    # A create is only confirmed when the created row was read back.
    if verb in ("create", "update") and status == CONFIRMED and not _effect_identifiers(observation):
        record["status"] = PARTIAL
        record["limitations"].append(
            "the response was successful but no created/changed record was identified"
        )
    record["record_sha256"] = record_hash(record)
    return record


# ------------------------------------------------------------------ validation
def confirmed_records(document):
    return [
        record
        for record in (document or {}).get("records") or ()
        if isinstance(record, dict) and record.get("status") == CONFIRMED
    ]


def confirmed_operations(document):
    """``{operation_id: [record, ...]}`` for records whose status is ``confirmed``."""
    found = {}
    for record in confirmed_records(document):
        found.setdefault(str(record.get("operation_id")), []).append(record)
    return found


def find_record(document, record_sha256):
    for record in (document or {}).get("records") or ():
        if isinstance(record, dict) and record.get("record_sha256") == record_sha256:
            return record
    return None


def validate_evidence(contract, document, plan=None):
    """Validate a sidecar against a contract, returning a pipeline result."""
    issues = []
    if not isinstance(document, dict):
        return result_codes.refused(
            result_codes.SCHEMA_INVALID,
            "the evidence sidecar must be a JSON object",
            [result_codes.issue("$", "evidence.type", "not an object")],
        )
    if document.get("operations_version") != EVIDENCE_VERSION:
        issues.append(
            result_codes.issue(
                "$.operations_version",
                "evidence.version",
                f"unsupported operations_version {document.get('operations_version')!r}",
            )
        )
    identity = contract.get("identity") or {}
    if str(document.get("plan_sha256") or "") != str(identity.get("plan_sha256") or ""):
        return result_codes.refused(
            result_codes.STALE_PLAN,
            "the evidence sidecar is bound to a different plan",
            [result_codes.issue("$.plan_sha256", "evidence.plan_mismatch", "plan hash differs")],
        )
    declared = set(contract_module.contract_operations(contract))
    seen = set()
    for index, record in enumerate(document.get("records") or ()):
        path = f"$.records[{index}]"
        if not isinstance(record, dict):
            issues.append(result_codes.issue(path, "evidence.type", "a record must be an object"))
            continue
        operation_id = str(record.get("operation_id") or "")
        if operation_id not in declared:
            issues.append(
                result_codes.issue(
                    path + ".operation_id",
                    "evidence.undeclared_operation",
                    f"{operation_id!r} is not a declared operation of this contract",
                )
            )
        if record.get("status") not in STATUSES:
            issues.append(
                result_codes.issue(path + ".status", "evidence.status", "unknown status")
            )
        if record.get("record_sha256") != record_hash(record):
            issues.append(
                result_codes.issue(
                    path, "evidence.tampered", "record_sha256 does not match the record"
                )
            )
        if str(record.get("plan_sha256") or "") != str(identity.get("plan_sha256") or ""):
            issues.append(
                result_codes.issue(path + ".plan_sha256", "evidence.plan_mismatch", "plan hash differs")
            )
        workflow = record.get("workflow") if record.get("workflow") else None
        if record.get("operation_verb") == "transition":
            if not workflow or not str(workflow.get("transition") or ""):
                issues.append(
                    result_codes.issue(
                        path + ".workflow", "evidence.transition_edge", "a transition needs its edge"
                    )
                )
            else:
                workflow = record.get("workflow")
                if not _edge_exists(contract, operation_id.partition(".")[0], workflow):
                    issues.append(
                        result_codes.issue(
                            path + ".workflow",
                            "evidence.transition_edge",
                            "the named workflow edge does not exist in this contract",
                        )
                    )
        expected = contract_module.operation_subject(contract, operation_id, workflow=workflow)
        if record.get("operation_subject_sha256") != contract_module.subject_hash(expected):
            issues.append(
                result_codes.issue(
                    path + ".operation_subject_sha256",
                    "evidence.subject_mismatch",
                    "the record does not describe this resource as the contract declares it",
                )
            )
        marker = (operation_id, record.get("record_sha256"))
        if marker in seen:
            issues.append(result_codes.issue(path, "evidence.duplicate", "the record is listed twice"))
        seen.add(marker)

    if issues:
        return result_codes.refused(
            result_codes.SCHEMA_CONFLICT, "the evidence sidecar does not validate", issues
        )
    return result_codes.ok("the evidence sidecar validates")


def _edge_exists(contract, resource_name, workflow):
    workflow_id = str(workflow.get("workflow_id") or "")
    transition = str(workflow.get("transition") or "")
    for item in contract.get("workflows") or ():
        if not isinstance(item, dict) or str(item.get("resource")) != resource_name:
            continue
        if workflow_id and str(item.get("id")) != workflow_id:
            continue
        for edge in item.get("transitions") or ():
            if isinstance(edge, dict) and str(edge.get("name")) == transition:
                return True
    return False


def missing_confirmations(contract, document):
    """Declared non-``read`` operations that no confirmed record establishes."""
    confirmed = confirmed_operations(document)
    found = []
    for operation_id in contract_module.contract_operations(contract):
        verb = operation_id.partition(".")[2]
        if verb == "read":
            continue
        records = confirmed.get(operation_id) or []
        if not records:
            found.append(operation_id)
            continue
        if verb == "transition":
            subjects = {str(record.get("operation_subject_sha256")) for record in records}
            if len(subjects) > 1:
                found.append(operation_id)
    return sorted(found)


# -------------------------------------------------------------------- sidecar
def read_evidence(audit_dir):
    return contract_module.read_json(audit_dir, EVIDENCE_FILE)


def write_evidence(audit_dir, document):
    from site_pipeline.artifacts import assert_target

    target = assert_target(audit_dir, EVIDENCE_FILE)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target


def now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


__all__ = [
    "CONFIRMED",
    "EVIDENCE_FILE",
    "EVIDENCE_VERSION",
    "EvidenceError",
    "OPERATION_VOCABULARY_VERSION",
    "PARTIAL",
    "REFUTED",
    "STATUSES",
    "SUBJECT_VERSION",
    "UNSUPPORTED",
    "confirmed_operations",
    "confirmed_records",
    "document_hash",
    "empty_document",
    "find_record",
    "missing_confirmations",
    "now",
    "read_evidence",
    "record_confirmation",
    "record_hash",
    "validate_evidence",
    "write_evidence",
]
