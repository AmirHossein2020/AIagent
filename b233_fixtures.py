"""Shared fixtures for the B2.3.3 suites.

Not a test module (no ``test_`` prefix), so discovery does not collect it.  Every
contract here comes from the real draft, adapted in place, so a fixture that stops
describing a valid contract fails the same way production would.
"""

import copy

from fullstack import contract as C
from fullstack import draft
from fullstack import operations as O
from site_semantics.analyze import analyze
from website_plan import adapt
from website_plan_tests import fixtures as wfx

CLASSIFICATION = {
    "class": 3,
    "architecture": "full_stack",
    "basis": "inferred",
    "evidence": ["marketplace"],
    "confidence": 0.6,
}

SITE = "dash.example.test"
_CACHE = {}


def dashboard():
    if not _CACHE:
        plan = adapt(wfx.dashboard_spec())
        analysis = analyze(plan)
        contract = draft.draft_contract(plan, analysis, CLASSIFICATION)
        _CACHE.update(plan=plan, analysis=analysis, contract=contract)
    return _CACHE["plan"], _CACHE["analysis"], copy.deepcopy(_CACHE["contract"])


def resource(contract, name="order"):
    for item in contract["resources"]:
        if item["name"] == name:
            return item
    raise AssertionError(f"no resource named {name!r}; have {[item['name'] for item in contract['resources']]}")


def add_field(contract, name="order", field="owner", field_type="int"):
    item = resource(contract, name)
    if not any(entry["name"] == field for entry in item["fields"]):
        item["fields"].append(
            {
                "name": field,
                "type": field_type,
                "required": False,
                "provenance": {"basis": "inferred", "confidence": 0.5},
            }
        )
    return field


def set_access(contract, name="order", **modes):
    item = resource(contract, name)
    for verb, mode in modes.items():
        item["access"][verb] = mode
    return item


def make_owner(contract, name="order", field=None, kind="owner", tenant_field=""):
    item = resource(contract, name)
    field = field or add_field(contract, name, "owner")
    if kind in ("tenant", "tenant_owner") and tenant_field:
        add_field(contract, name, tenant_field, "int")
    item["ownership"] = {"kind": kind, "field": field, "tenant_field": tenant_field}
    return item


def add_role(contract, role_id="staff", principal="staff", anonymous=False, grants=None):
    contract["roles"].append(
        {
            "id": role_id,
            "name": role_id.replace("_", " ").title(),
            "anonymous": anonymous,
            "principal": principal,
            "grants": grants or [],
        }
    )
    return contract


def add_operation(contract, name="order", verb="create", mode="authenticated", state="observed"):
    item = resource(contract, name)
    item["access"][verb] = mode
    item["provenance"]["entity_state"] = state
    if not item["provenance"]["evidence"]:
        item["provenance"]["evidence"] = ["page-orders"]
    if not item["capabilities"]:
        item["capabilities"] = [
            {
                "id": f"cap.{name}_management",
                "classification": "observed",
                "assumption_id": "",
                "resources": [name],
                "operation_ids": [],
            }
        ]
    item["capabilities"][0]["operation_ids"] = sorted(
        set(item["capabilities"][0]["operation_ids"]) | {f"{name}.{verb}"}
    )
    return contract


def add_workflow(contract, name="order", actor="staff"):
    add_role(contract, actor, principal="staff")
    item = resource(contract, name)
    item["lifecycle"] = {"status_states": ["new", "shipped"], "initial": "new"}
    contract["workflows"].append(
        {
            "id": "wf.ship",
            "name": "ship an order",
            "resource": name,
            "actor": actor,
            "trigger": "manual",
            "required_approval_types": ["workflow"],
            "preconditions": [],
            "transitions": [
                {
                    "name": "ship",
                    "from": "new",
                    "to": "shipped",
                    "guard": "",
                    "effects": ["update_status"],
                    "idempotency": False,
                    "irreversible": True,
                    "defaulted": False,
                }
            ],
            "invariants": [],
        }
    )
    return contract


def observation(verb="create", *, status=201, effects=("create_record",), identifier="42", mode="fixture"):
    kind = effects[0] if effects else ""
    return {
        "mode": mode,
        "origin": "http://127.0.0.1:8000",
        "started_at": "2026-11-29T10:00:00+00:00",
        "request": {"method": "POST", "path": "/items/", "fields": ["name"]},
        "response": {"status": status, "location": "", "excerpt": ""},
        "expected_effects": list(effects),
        "observed_effects": (
            [{"kind": kind, "path": "/items/", "identifier": identifier, "detail": "fixture"}]
            if effects
            else []
        ),
        "auth_required": "none",
        "confidence": 0.9,
        "validation": {"status": status, "errors": []},
        "idempotency": {"tested": False, "second_effect": "unknown"},
        "reversal": {"performed": False, "result": "not_applicable"},
        "limitations": [],
    }


def evidence(contract, operations, **kwargs):
    document = O.empty_document(contract)
    for operation in operations:
        verb = operation.partition(".")[2]
        record = O.record_confirmation(
            contract,
            operation,
            observation(verb, **kwargs),
            workflow=(
                {"workflow_id": "wf.ship", "transition": "ship", "from": "new", "to": "shipped"}
                if verb == "transition"
                else None
            ),
        )
        document["records"].append(record)
    return document


def hashes(contract):
    return C.hashes_of(contract)


def approval(contract, kind="schema", *, operations=(), pins=None, **extra):
    record = {
        "approval_version": "2.1",
        "approval_id": f"apr-{kind}",
        "type": kind,
        "statement": "Approved exactly as described in this record.",
        "scope": "the application contract",
        "site": SITE,
        "approved_by": "owner@example.test",
        "approved_at": "2026-11-29T10:00:00+00:00",
        "explicit_approval": True,
        "plan_sha256": contract["identity"]["plan_sha256"],
        "payload_sha256": C.payload_hash(contract),
        "subject_hashes": {},
        "capability_ids": [],
        "resource_ids": [],
        "workflow_ids": [],
        "field_paths": [],
        "operation_ids": list(operations),
        "operation_confirmations": dict(pins or {}),
    }
    record.update(extra)
    return record


def covering(contract, evidence_document=None, operations=()):
    """Approvals that cover every resource and pin every declared operation."""
    records = [approval(contract, "architecture")]
    records.append(
        approval(
            contract,
            "authentication",
            subject_hashes={"access_sha256": C.section_hashes(contract)["access_sha256"]},
            approval_id="apr-authentication",
        )
    )
    pins = {}
    if evidence_document is not None:
        for record in evidence_document.get("records") or ():
            if record.get("status") == "confirmed":
                pins[record["operation_id"]] = record["record_sha256"]
    records.append(
        approval(
            contract,
            "schema",
            approval_id="apr-schema",
            subject_hashes={"schema_sha256": C.section_hashes(contract)["schema_sha256"]},
            resource_ids=[item["id"] for item in contract["resources"]],
            operations=operations,
            pins=pins,
        )
    )
    return records
