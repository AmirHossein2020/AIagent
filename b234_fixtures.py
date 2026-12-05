"""The controlled B2.3.4 acceptance fixture: a small but genuinely functional app.

The contract is written by hand rather than drafted, because this is a *sealed
input* fixture: it must describe exactly the application the acceptance test
expects to generate (one tenant boundary, one relation, one workflow), and a
draft changes when the semantic analyser changes.

Nothing here is a fake demo. :func:`sealed_audit` performs the real lifecycle —
write, validate, preview, approve, finalize — and returns a directory that
:func:`fullstack.generation.generate.generate` accepts. The resulting project is
then run for real: Django checks, migrations, migrations against a temporary
database, the generated test suite and a live HTTP session flow.
"""

import hashlib
import json
from pathlib import Path

from fullstack import approvals as approvals_module
from fullstack import contract as C
from fullstack import lifecycle
from fullstack import operations as O

SITE = "acceptance.example.test"
PLAN_SHA = hashlib.sha256(b"b234-acceptance-plan").hexdigest()


def _field(name, field_type, required=True, basis="observed"):
    provenance = {"basis": basis, "evidence": ["fixture:b234"]}
    if basis == "inferred":
        provenance = {"basis": "inferred", "confidence": 0.7}
    return {"name": name, "type": field_type, "required": required, "provenance": provenance}


def contract():
    return {
        "contract_version": "1.1",
        "contract_id": "app-b234acceptance",
        "created_by_phase": "B2.3.4",
        "identity": {
            "plan_id": "plan-b234",
            "plan_sha256": PLAN_SHA,
            "reconstruction_id": "rec-b234",
            "project_name": "Order Desk",
            "source_url": f"https://{SITE}/",
            "origin": f"https://{SITE}",
        },
        "classification": {
            "class": 3,
            "architecture": "full_stack",
            "basis": "inferred",
            "evidence": ["fixture:orders", "fixture:tenants"],
            "confidence": 0.8,
        },
        "project": {"django_project": "order_desk", "apps": ["customers", "orders"], "settings_profile": "base"},
        "resources": [
            {
                "id": "res.customer",
                "name": "customer",
                "model": "customer",
                "app": "customers",
                "identity": {"label": "Customer", "natural_key": ["tenant", "name"]},
                "fields": [
                    _field("name", "str"),
                    _field("owner", "int"),
                    _field("tenant", "int"),
                ],
                "relations": [],
                "constraints": [],
                "lifecycle": {"status_states": [], "initial": ""},
                "ownership": {"kind": "tenant_owner", "field": "owner", "tenant_field": "tenant"},
                "access": {
                    "read": "authenticated",
                    "create": "authenticated",
                    "update": "none",
                    "delete": "none",
                    "transition": "none",
                },
                "sensitivity": {},
                "capabilities": [
                    {
                        "id": "cap.customer_management",
                        "classification": "observed",
                        "assumption_id": "",
                        "resources": ["customer"],
                        "operation_ids": ["customer.create", "customer.read"],
                    }
                ],
                "provenance": {"entity_state": "observed", "evidence": ["fixture:customers"], "assumption_ids": []},
            },
            {
                "id": "res.order",
                "name": "order",
                "model": "order",
                "app": "orders",
                "identity": {"label": "Order", "natural_key": ["tenant", "name"]},
                "fields": [
                    _field("name", "str"),
                    _field("quantity", "int"),
                    _field("status", "str"),
                    _field("owner", "int"),
                    _field("tenant", "int"),
                    _field("note", "text", required=False, basis="inferred"),
                ],
                "relations": [{"from": "customer", "to": "customer", "kind": "fk", "on_delete": "PROTECT"}],
                "constraints": [],
                "lifecycle": {"status_states": ["new", "shipped"], "initial": "new"},
                "ownership": {"kind": "tenant_owner", "field": "owner", "tenant_field": "tenant"},
                "access": {
                    "read": "authenticated",
                    "create": "authenticated",
                    "update": "owner",
                    "delete": "none",
                    "transition": "staff",
                },
                "sensitivity": {},
                "capabilities": [
                    {
                        "id": "cap.order_management",
                        "classification": "observed",
                        "assumption_id": "",
                        "resources": ["order"],
                        "operation_ids": [
                            "order.create",
                            "order.read",
                            "order.transition",
                            "order.update",
                        ],
                    }
                ],
                "provenance": {"entity_state": "observed", "evidence": ["fixture:orders"], "assumption_ids": []},
            },
        ],
        "workflows": [
            {
                "id": "wf.ship",
                "name": "Ship an order",
                "resource": "order",
                "actor": "manager",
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
        ],
        "roles": [
            {
                "id": "manager",
                "name": "Manager",
                "anonymous": False,
                "principal": "staff",
                "grants": [
                    {"resource": "order", "operations": ["read", "transition"], "scope": "all"},
                ],
            }
        ],
        "invariants": [
            {
                "id": "inv.tenant_isolation",
                "statement": "A caller never sees or changes another tenant's rows.",
                "enforced_by": "test",
            }
        ],
        "provenance": {"evidence_index": {}, "assumption_ledger": {}},
        "unknowns": [],
        "integration": {"external_services": []},
    }


def _observation(verb):
    effects = ["update_status"] if verb == "transition" else ["create_record"]
    return {
        "mode": "fixture",
        "origin": "http://127.0.0.1:8000",
        "started_at": "2026-11-30T09:00:00+00:00",
        "request": {"method": "POST", "path": "/api/order/", "fields": ["name"]},
        "response": {"status": 201 if verb != "update" else 200, "location": "", "excerpt": ""},
        "expected_effects": effects,
        "observed_effects": [
            {
                "kind": effects[0],
                "path": "/api/order/",
                "identifier": "1",
                "detail": "fixture observation",
            }
        ],
        "auth_required": "required",
        "confidence": 0.9,
        "validation": {"status": 200, "errors": []},
        "idempotency": {"tested": False, "second_effect": "unknown"},
        "reversal": {"performed": False, "result": "not_applicable"},
        "limitations": [],
    }


def evidence(document):
    result = O.empty_document(document)
    for operation in ("customer.create", "order.create", "order.update", "order.transition"):
        verb = operation.partition(".")[2]
        result["records"].append(
            O.record_confirmation(
                document,
                operation,
                _observation(verb),
                workflow=(
                    {"workflow_id": "wf.ship", "transition": "ship", "from": "new", "to": "shipped"}
                    if verb == "transition"
                    else None
                ),
            )
        )
    return result


def _approval(document, kind, *, approval_id, **extra):
    record = {
        "approval_version": "2.1",
        "approval_id": approval_id,
        "type": kind,
        "statement": "Approved exactly as described in this record.",
        "scope": "the acceptance contract",
        "site": SITE,
        "approved_by": "owner@example.test",
        "approved_at": "2026-11-30T09:00:00+00:00",
        "explicit_approval": True,
        "plan_sha256": document["identity"]["plan_sha256"],
        "payload_sha256": C.payload_hash(document),
        "subject_hashes": {},
        "capability_ids": [],
        "resource_ids": [],
        "workflow_ids": [],
        "field_paths": [],
        "operation_ids": [],
        "operation_confirmations": {},
    }
    record.update(extra)
    return record


def approvals(document, evidence_document):
    pins = {
        record["operation_id"]: record["record_sha256"]
        for record in evidence_document["records"]
        if record.get("status") == "confirmed"
    }
    sections = C.section_hashes(document)
    return [
        _approval(document, "architecture", approval_id="apr-architecture"),
        _approval(
            document,
            "authentication",
            approval_id="apr-authentication",
            subject_hashes={"access_sha256": sections["access_sha256"]},
        ),
        _approval(
            document,
            "schema",
            approval_id="apr-schema",
            resource_ids=[resource["id"] for resource in document["resources"]],
            operation_ids=["customer.create", "order.create", "order.update", "order.transition"],
            operation_confirmations=pins,
            subject_hashes={"schema_sha256": sections["schema_sha256"]},
        ),
        _approval(
            document,
            "workflow",
            approval_id="apr-workflow",
            workflow_ids=["wf.ship"],
            subject_hashes={"workflow_sha256": sections["workflow_sha256"]},
        ),
    ]


def sealed_audit(directory):
    """Run the real lifecycle and return the sealed directory."""
    audit = Path(directory)
    audit.mkdir(parents=True, exist_ok=True)
    document = contract()
    sidecar = evidence(document)
    C.write_contract(audit, document, C.hashes_of(document))
    O.write_evidence(audit, sidecar)

    steps = {
        "validate": lifecycle.validate(audit),
        "preview": lifecycle.render_preview(audit),
        "approvals": lifecycle.record_approvals(audit, approvals(document, sidecar)),
        "finalize": lifecycle.finalize(audit),
    }
    for name, result in steps.items():
        if not result.ok:
            raise AssertionError(f"{name} failed: {result.code} {result.message} {result.issues} {result.details}")
    return audit


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


__all__ = ["SITE", "approvals", "contract", "evidence", "sealed_audit"]
