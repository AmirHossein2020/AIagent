"""The B2.3.5 controlled fixture: plan, owner facts and approvals.

The plan comes from the real Phase 3 builder over a recorded inspection
(``site_spec_tests.fixtures.authoring_form_site``), so the contract's resources and
fields are produced by the same path a URL run uses. The owner facts are the
product decisions no inspector may invent: access modes, the tenant boundary, a
lifecycle and one staff-only transition. Approvals are written in the shape the
approval API validates, and are issued by a test owner through
``fullstack.lifecycle.record_approvals`` — never by the intake.
"""

import json
from pathlib import Path

from fullstack import contract as C
from site_spec import build_spec, validate_spec
from site_spec_tests import fixtures as spec_fixtures
from website_plan import adapt, validate_plan

SITE = "https://example.test"
OWNER = "owner@example.test"


def functional_spec():
    """The recorded inspection of the controlled editorial desk."""
    spec = build_spec(spec_fixtures.authoring_form_site())
    assert validate_spec(spec).ok, validate_spec(spec).issues
    return spec


def functional_plan():
    plan = adapt(functional_spec())
    report = validate_plan(plan)
    assert report.ok, report.errors
    return plan


def plan_file(directory):
    """Write the plan and return its path (the documented offline intake path)."""
    target = Path(directory) / "website_plan.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(functional_plan(), indent=2), encoding="utf-8")
    return target


def _added_field(name, field_type, required=False):
    return {
        "name": name,
        "type": field_type,
        "required": required,
        "provenance": {
            "basis": "inferred",
            "confidence": 0.9,
            "note": "an essential product requirement declared by the owner; no page shows this column",
        },
    }


def facts():
    """Owner decisions for the controlled fixture. Access is stated, never assumed."""
    return {
        "facts_version": "1.0",
        "resources": {
            "post": {
                "access": {
                    "read": "authenticated",
                    "create": "authenticated",
                    "update": "owner",
                    "delete": "none",
                    "transition": "staff",
                },
                "ownership": {"kind": "tenant_owner", "field": "owner", "tenant_field": "tenant"},
                "lifecycle": {"status_states": ["draft", "published"], "initial": "draft"},
                "identity": {"label": "Post", "natural_key": ["tenant", "title"]},
                "fields": [
                    _added_field("status", "str", required=True),
                    _added_field("owner", "int", required=True),
                    _added_field("tenant", "int", required=True),
                ],
            }
        },
        "roles": [
            {
                "id": "editor",
                "name": "Editor",
                "anonymous": False,
                "principal": "staff",
                "grants": [{"resource": "post", "operations": ["read", "transition"], "scope": "all"}],
            }
        ],
        "workflows": [
            {
                "id": "wf.publish",
                "name": "Publish a post",
                "resource": "post",
                "actor": "editor",
                "trigger": "manual",
                "required_approval_types": ["workflow"],
                "preconditions": [],
                "transitions": [
                    {
                        "name": "publish",
                        "from": "draft",
                        "to": "published",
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
    }


def operation_fact(operation_id, observation, workflow=None):
    return {"operation_id": operation_id, "observation": observation, "workflow": workflow}


def approvals_for(contract, evidence):
    """Test-owner approvals, bound to the payload and each confirmed record."""
    pins = {
        record["operation_id"]: record["record_sha256"]
        for record in evidence["records"]
        if record.get("status") == "confirmed"
    }
    sections = C.section_hashes(contract)
    operation_ids = sorted(pins)

    def record(kind, approval_id, **extra):
        entry = {
            "approval_version": "2.1",
            "approval_id": approval_id,
            "type": kind,
            "statement": "Approved exactly as described in this record (B2.3.5 test owner).",
            "scope": "the controlled fixture contract",
            "site": SITE,
            "approved_by": OWNER,
            "approved_at": "2026-11-30T12:00:00+00:00",
            "explicit_approval": True,
            "plan_sha256": contract["identity"]["plan_sha256"],
            "payload_sha256": C.payload_hash(contract),
            "subject_hashes": {},
            "capability_ids": [],
            "resource_ids": [],
            "workflow_ids": [],
            "field_paths": [],
            "operation_ids": [],
            "operation_confirmations": {},
        }
        entry.update(extra)
        return entry

    return [
        record("architecture", "apr-b235-architecture"),
        record(
            "authentication",
            "apr-b235-authentication",
            subject_hashes={"access_sha256": sections["access_sha256"]},
        ),
        record(
            "schema",
            "apr-b235-schema",
            resource_ids=[resource["id"] for resource in contract["resources"]],
            operation_ids=operation_ids,
            operation_confirmations=pins,
            subject_hashes={"schema_sha256": sections["schema_sha256"]},
        ),
        record(
            "workflow",
            "apr-b235-workflow",
            workflow_ids=["wf.publish"],
            subject_hashes={"workflow_sha256": sections["workflow_sha256"]},
        ),
    ]


__all__ = [
    "OWNER",
    "SITE",
    "approvals_for",
    "facts",
    "functional_plan",
    "functional_spec",
    "operation_fact",
    "plan_file",
]
