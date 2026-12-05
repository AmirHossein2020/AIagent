"""B2.3.2 acceptance tests: contract, payload hashing, approvals, lifecycle.

Every test exercises a producer, not a constant. The seven reserved result codes
each have a positive path and at least one negative/boundary path here, and the
lifecycle tests walk the artefact directory the way a caller would, so a rule that
only exists in a docstring fails.
"""

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from fullstack import approvals, contract as C, draft, lifecycle, results
from site_pipeline import result as pipeline_result
from site_pipeline.gate import authorize
from site_semantics.analyze import analyze
from site_semantics.architecture import decide
from site_spec import build_spec
from site_spec_tests import fixtures as site
from website_plan import adapt
from website_plan_tests import fixtures as wfx

SCHEMA_FILE = Path(__file__).with_name("fullstack") / "contract.schema.json"
MOZILLA_PLAN = Path(__file__).resolve().parent / "f22_audit" / "mozilla.org" / "plan" / "website_plan.json"
CLASSIFICATION = {
    "class": 3,
    "architecture": "full_stack",
    "basis": "inferred",
    "evidence": ["marketplace"],
    "confidence": 0.6,
}

_CACHE = {}


def dashboard():
    """One plan/analysis pair, built once: the semantic layer is not under test."""
    if not _CACHE:
        plan = adapt(wfx.dashboard_spec())
        analysis = analyze(plan)
        _CACHE["plan"] = plan
        _CACHE["analysis"] = analysis
        _CACHE["contract"] = draft.draft_contract(plan, analysis, CLASSIFICATION)
    return _CACHE["plan"], _CACHE["analysis"], copy.deepcopy(_CACHE["contract"])


def codes(report):
    return [issue["code"] for issue in report.issues]


def approval(hashes, kind="schema", **extra):
    record = {
        "approval_version": "2.0",
        "approval_id": f"apr-{kind}",
        "type": kind,
        "statement": "Approved exactly as described in this record.",
        "scope": "the dashboard schema, workflow and access model",
        "site": "dash.example.test",
        "approved_by": "owner@example.test",
        "approved_at": "2026-11-28T10:00:00+00:00",
        "explicit_approval": True,
        "plan_sha256": hashes["plan_sha256"],
        "payload_sha256": hashes["payload_sha256"],
        "subject_hashes": {},
        "capability_ids": [],
        "resource_ids": [],
        "workflow_ids": [],
        "field_paths": [],
        "operation_ids": [],
    }
    record.update(extra)
    return record


def capability_of(contract, resource_name):
    """The resource's first capability, created when the draft attached none."""
    for resource in contract["resources"]:
        if resource["name"] != resource_name:
            continue
        if not resource["capabilities"]:
            resource["capabilities"] = [
                {
                    "id": f"cap.{resource_name}_management",
                    "classification": "observed",
                    "assumption_id": "",
                    "resources": [resource_name],
                    "operation_ids": [],
                }
            ]
        return resource["capabilities"][0]
    raise AssertionError(f"no resource named {resource_name!r}")


def with_operations(contract, resource_name, operations, *, access="authenticated", state="observed"):
    """Declare operations the way a 1.1 contract would, or the checks never run."""
    for resource in contract["resources"]:
        if resource["name"] == resource_name:
            for verb in ("create", "update", "delete", "transition"):
                resource["access"][verb] = access
            resource["provenance"]["entity_state"] = state
            resource["provenance"]["evidence"] = resource["provenance"].get("evidence") or ["page-orders"]
            break
    capability_of(contract, resource_name)["operation_ids"] = list(operations)
    return contract


def evidence_for(contract, operations):
    """A confirmation sidecar for the named operations, built by the real producer."""
    from fullstack import operations as operations_module

    document = operations_module.empty_document(contract)
    for operation in operations:
        verb = operation.partition(".")[2]
        kind = "create_record" if verb == "create" else ("snapshot_field" if verb == "delete" else "update_status")
        observation = {
            "mode": "fixture",
            "origin": "http://127.0.0.1:8000",
            "started_at": "2026-11-29T10:00:00+00:00",
            "request": {"method": "POST", "path": f"/{operation.partition('.')[0]}/", "fields": ["name"]},
            "response": {"status": 201, "location": "", "excerpt": ""},
            "expected_effects": [kind],
            "observed_effects": [{"kind": kind, "path": "/", "identifier": "42", "detail": "fixture"}],
            "auth_required": "none",
            "confidence": 0.9,
            "validation": {"status": 201, "errors": []},
            "idempotency": {"tested": False, "second_effect": "unknown"},
            "reversal": {"performed": False, "result": "not_applicable"},
            "limitations": [],
        }
        document["records"].append(
            operations_module.record_confirmation(contract, operation, observation)
        )
    return document


def covering_schema_approvals(contract, hashes):
    return [
        approval(hashes, "architecture"),
        approval(hashes, "authentication", subject_hashes={"access_sha256": hashes["access_sha256"]}),
        approval(
            hashes,
            "schema",
            subject_hashes={"schema_sha256": hashes["schema_sha256"]},
            resource_ids=[resource["id"] for resource in contract["resources"]],
        ),
    ]


class AuditCase(unittest.TestCase):
    """Shared scaffolding: a sealed-writable audit directory in a temp folder."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.audit = Path(self._tmp.name)
        self.plan, self.analysis, self.contract = dashboard()

    def write(self, contract=None):
        contract = contract if contract is not None else self.contract
        C.write_contract(self.audit, contract, C.hashes_of(contract))
        return C.hashes_of(contract)

    def validated(self, contract=None):
        """Write + validate + preview, i.e. the directory at the preview stage."""
        self.write(contract)
        self.assertTrue(lifecycle.validate(self.audit, self.plan).ok, lifecycle.validate(self.audit, self.plan).issues)
        self.assertTrue(lifecycle.render_preview(self.audit, self.plan).ok)

    def approve(self, records):
        result = lifecycle.record_approvals(self.audit, records, self.plan)
        self.assertTrue(result.ok, result.to_dict())
        return result


class ContractSchemaTests(AuditCase):
    def test_a_drafted_contract_is_accepted(self):
        report = C.validate_contract(self.contract, self.plan)
        self.assertTrue(report.ok, report.sorted_issues())
        self.assertEqual(report.details["payload_sha256"], C.payload_hash(self.contract))

    def test_the_draft_declares_no_operation_and_no_access(self):
        for resource in self.contract["resources"]:
            self.assertEqual(C.contract_operations({"resources": [resource]}), [])
            self.assertEqual(
                resource["access"],
                {"read": "none", "create": "none", "update": "none", "delete": "none", "transition": "none"},
            )
            self.assertFalse(any(cap["operation_ids"] for cap in resource["capabilities"]))
        self.assertEqual(C.contract_operations(self.contract), [])

    def test_a_missing_top_level_key_is_rejected(self):
        broken = copy.deepcopy(self.contract)
        del broken["workflows"]
        report = C.validate_contract(broken)
        self.assertEqual(report.code, results.SCHEMA_INVALID)
        self.assertIn("contract.missing_key", codes(report))

    def test_an_unknown_schema_version_is_rejected(self):
        broken = copy.deepcopy(self.contract)
        broken["contract_version"] = "9.9"
        report = C.validate_contract(broken)
        self.assertEqual(report.code, results.SCHEMA_INVALID)
        self.assertIn("contract.version", codes(report))

    def test_an_unknown_top_level_key_is_rejected(self):
        broken = copy.deepcopy(self.contract)
        broken["approved"] = True
        report = C.validate_contract(broken)
        self.assertIn("contract.unknown_key", codes(report))

    def test_a_payload_may_not_carry_an_approval_or_hash_section(self):
        for key, value in (("approvals", []), ("hashes", {}), ("api", {})):
            broken = copy.deepcopy(self.contract)
            broken[key] = value
            self.assertIn("contract.payload_key", codes(C.validate_contract(broken)), key)

    def test_a_resource_may_not_declare_a_lifecycle_state_field(self):
        broken = copy.deepcopy(self.contract)
        broken["lifecycle_state"] = "approval"
        self.assertIn("contract.unknown_key", codes(C.validate_contract(broken)))

    def test_an_unsupported_field_type_is_rejected(self):
        broken = copy.deepcopy(self.contract)
        broken["resources"][0]["fields"][0]["type"] = "jsonb"
        report = C.validate_contract(broken)
        self.assertIn("contract.field_type", codes(report))

    def test_a_field_with_unknown_provenance_cannot_become_a_column(self):
        broken = copy.deepcopy(self.contract)
        broken["resources"][0]["fields"][0]["provenance"] = {"basis": "unknown"}
        self.assertIn("contract.field_unknown", codes(C.validate_contract(broken)))

    def test_an_observed_field_without_evidence_is_rejected(self):
        broken = copy.deepcopy(self.contract)
        broken["resources"][0]["fields"][0]["provenance"] = {"basis": "observed", "evidence": []}
        self.assertIn("contract.evidence", codes(C.validate_contract(broken)))

    def test_an_inferred_field_must_state_confidence(self):
        broken = copy.deepcopy(self.contract)
        broken["resources"][0]["fields"][0]["provenance"] = {"basis": "inferred"}
        self.assertIn("contract.range", codes(C.validate_contract(broken)))

    def test_an_unknown_access_mode_is_rejected(self):
        broken = copy.deepcopy(self.contract)
        broken["resources"][0]["access"]["read"] = "everyone"
        self.assertIn("contract.enum", codes(C.validate_contract(broken)))

    def test_an_absent_access_declaration_is_the_missing_access_model(self):
        broken = copy.deepcopy(self.contract)
        del broken["resources"][0]["access"]["delete"]
        report = C.validate_contract(broken)
        self.assertEqual(report.code, results.MISSING_ACCESS_MODEL)
        self.assertEqual(report.details["resources"], [self.contract["resources"][0]["name"]])

    def test_a_capability_id_must_be_namespaced(self):
        broken = copy.deepcopy(self.contract)
        capability_of(broken, "order")["id"] = "orders"
        self.assertIn("contract.capability", codes(C.validate_contract(broken)))

    def test_an_operation_verb_outside_the_vocabulary_is_rejected(self):
        broken = copy.deepcopy(self.contract)
        with_operations(broken, "order", ["order.publish"])
        report = C.validate_contract(broken)
        self.assertIn("contract.operation", codes(report))

    def test_an_operation_may_not_name_an_undeclared_resource(self):
        broken = copy.deepcopy(self.contract)
        with_operations(broken, "order", ["ghost.create"])
        report = C.validate_contract(broken)
        self.assertIn("contract.operation_resource", codes(report))

    def test_an_invented_resource_conflicts_with_the_plan(self):
        broken = copy.deepcopy(self.contract)
        ghost = copy.deepcopy(broken["resources"][0])
        ghost["id"] = "res.ghost"
        ghost["name"] = ghost["model"] = ghost["app"] = "ghost"
        broken["resources"].append(ghost)
        report = C.validate_contract(broken, self.plan)
        self.assertEqual(report.code, results.SCHEMA_CONFLICT)
        self.assertIn("resource.undeclared", codes(report))

    def test_a_retyped_field_conflicts_with_the_plan(self):
        broken = copy.deepcopy(self.contract)
        broken["resources"][1]["fields"][0]["type"] = "int"
        report = C.validate_contract(broken, self.plan)
        self.assertEqual(report.code, results.SCHEMA_CONFLICT)
        self.assertIn("resource.field_type_conflict", codes(report))

    def test_a_contract_bound_to_another_plan_conflicts(self):
        broken = copy.deepcopy(self.contract)
        other = copy.deepcopy(self.plan)
        other["source"]["plan_id"] = "wplan-000000000000"
        report = C.validate_contract(broken, other)
        self.assertEqual(report.code, results.SCHEMA_CONFLICT)
        self.assertIn("contract.plan_hash_mismatch", codes(report))

    def test_the_json_schema_matches_the_python_vocabularies(self):
        schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        self.assertEqual(sorted(schema["required"]), sorted(C.TOP_LEVEL_KEYS))
        self.assertEqual(schema["properties"]["contract_version"]["enum"], list(C.SUPPORTED_VERSIONS))
        self.assertEqual(schema["properties"]["classification"]["properties"]["architecture"]["enum"], list(C.ARCHITECTURES))
        resource = schema["$defs"]["resource"]
        self.assertEqual(sorted(resource["required"]), sorted(C.REQUIRED["resource"]))
        field = schema["$defs"]["field"]
        self.assertEqual(sorted(field["required"]), sorted(C.REQUIRED["field"]))
        self.assertEqual(field["properties"]["type"]["enum"], ["str", "text", "int", "float", "decimal", "bool", "date", "datetime"])
        self.assertEqual(schema["$defs"]["access_mode"]["enum"], list(C.ACCESS_MODES))
        self.assertEqual(schema["$defs"]["entity_state"]["enum"], list(C.ENTITY_STATES))
        self.assertEqual(
            schema["$defs"]["capability"]["properties"]["classification"]["enum"], list(C.CAPABILITY_CLASSES)
        )
        self.assertEqual(schema["$defs"]["operation_verb"]["enum"], list(C.OPERATION_VERBS))
        self.assertEqual(schema["$defs"]["approval_type"]["enum"], list(C.APPROVAL_TYPES))
        self.assertEqual(
            schema["$defs"]["transition"]["properties"]["effects"]["items"]["enum"], list(C.EFFECTS)
        )
        self.assertEqual(
            schema["$defs"]["resource"]["properties"]["ownership"]["properties"]["kind"]["enum"],
            list(C.OWNERSHIP_KINDS),
        )
        self.assertEqual(schema["$defs"]["grant"]["properties"]["scope"]["enum"], list(C.GRANT_SCOPES))
        self.assertEqual(schema["$defs"]["sensitivity"]["enum"], list(C.SENSITIVITY_LEVELS))
        self.assertEqual(schema["$defs"]["invariant"]["properties"]["enforced_by"]["enum"], list(C.ENFORCED_BY))


class HashingTests(AuditCase):
    def test_the_hash_is_deterministic(self):
        self.assertEqual(C.payload_hash(self.contract), C.payload_hash(copy.deepcopy(self.contract)))

    def test_key_order_does_not_change_the_hash(self):
        reordered = {key: self.contract[key] for key in reversed(list(self.contract))}
        self.assertEqual(C.payload_hash(reordered), C.payload_hash(self.contract))

    def test_list_order_is_part_of_the_document(self):
        swapped = copy.deepcopy(self.contract)
        swapped["resources"].reverse()
        self.assertNotEqual(C.payload_hash(swapped), C.payload_hash(self.contract))

    def test_unicode_and_persian_content_hashes_stably(self):
        first = copy.deepcopy(self.contract)
        second = copy.deepcopy(self.contract)
        first["unknowns"].append(
            {"scope": "copy", "capability": "", "conclusive": False, "explanation": "متن فارسی عروسک دست‌ساز"}
        )
        second["unknowns"].append(
            {"scope": "copy", "capability": "", "conclusive": False, "explanation": "متن فارسی عروسک دست‌ساز"}
        )
        self.assertEqual(C.payload_hash(first), C.payload_hash(second))
        self.assertNotEqual(C.payload_hash(first), C.payload_hash(self.contract))
        payload = C.canonical_text(C.payload_of(first))
        self.assertIn("عروسک", payload)
        self.assertEqual(C.payload_hash(first), hashlib.sha256(payload.encode("utf-8")).hexdigest())

    def test_a_sidecar_key_and_a_hash_key_are_excluded_at_any_depth(self):
        decorated = copy.deepcopy(self.contract)
        decorated["hashes"] = {"payload_sha256": "0" * 64}
        decorated["api"] = {"openapi_sha256": "1" * 64}
        decorated["resources"][0]["snapshot_sha256"] = "2" * 64
        self.assertEqual(C.payload_hash(decorated), C.payload_hash(self.contract))

    def test_a_payload_that_declares_api_sha256_is_refused(self):
        broken = copy.deepcopy(self.contract)
        capability_of(broken, "customer")["api_sha256"] = "3" * 64
        report = C.validate_contract(broken)
        self.assertIn("payload.api_hash", codes(report))

    def test_a_payload_change_changes_the_hash(self):
        changed = copy.deepcopy(self.contract)
        changed["resources"][0]["fields"][0]["required"] = not changed["resources"][0]["fields"][0]["required"]
        self.assertNotEqual(C.payload_hash(changed), C.payload_hash(self.contract))

    def test_tampering_with_the_stored_payload_is_detected(self):
        self.validated()
        stored = json.loads((self.audit / C.CONTRACT_FILE).read_text(encoding="utf-8"))
        stored["resources"][0]["access"]["read"] = "public"
        (self.audit / C.CONTRACT_FILE).write_text(json.dumps(stored), encoding="utf-8")
        state, result = lifecycle.derive_state(self.audit, self.plan)
        self.assertEqual(state, "draft")
        self.assertEqual(result.code, results.STALE_PLAN)

    def test_a_missing_hash_sidecar_returns_the_contract_to_draft(self):
        self.write()
        (self.audit / C.HASHES_FILE).unlink()
        hashes = C.read_json(self.audit, C.HASHES_FILE)
        self.assertIsNone(hashes)
        self.assertEqual(lifecycle.derive_state(self.audit, self.plan)[0], "draft")

    def test_a_malformed_hash_in_the_sidecar_returns_the_contract_to_draft(self):
        self.write()
        stored = json.loads((self.audit / C.HASHES_FILE).read_text(encoding="utf-8"))
        stored["payload_sha256"] = "not-a-hash"
        (self.audit / C.HASHES_FILE).write_text(json.dumps(stored), encoding="utf-8")
        state, result = lifecycle.derive_state(self.audit, self.plan)
        self.assertEqual(state, "draft")
        self.assertEqual(result.code, results.STALE_PLAN)

    def test_a_sidecar_only_change_keeps_the_payload_hash(self):
        hashes = self.write()
        before = C.payload_hash(C.read_contract(self.audit))
        record = approval(hashes, "architecture")
        self.approve([record])
        stored = json.loads((self.audit / C.APPROVALS_FILE).read_text(encoding="utf-8"))
        stored["approvals"][0]["statement"] = "A longer replacement statement for the same payload."
        (self.audit / C.APPROVALS_FILE).write_text(json.dumps(stored), encoding="utf-8")
        after = C.payload_hash(C.read_contract(self.audit))
        self.assertEqual(before, after)


class ApprovalTests(AuditCase):
    def setUp(self):
        super().setUp()
        self.validated()
        self.hashes = C.hashes_of(self.contract)

    def test_a_scoped_approval_is_accepted(self):
        records = covering_schema_approvals(self.contract, self.hashes)
        report = approvals.validate_approvals(self.contract, records)
        self.assertTrue(report.result.ok, report.result.to_dict())
        self.assertEqual(len(report.approvals), 3)

    def test_an_approval_for_another_contract_is_not_bound_to_this_plan(self):
        foreign = approval(self.hashes, "architecture", plan_sha256="a" * 64)
        report = approvals.validate_approvals(self.contract, [foreign])
        self.assertEqual(report.result.code, results.PLAN_HASH_REQUIRED)

    def test_an_approval_without_a_plan_hash_cannot_be_used(self):
        record = approval(self.hashes, "architecture", plan_sha256="")
        report = approvals.validate_approvals(self.contract, [record])
        self.assertEqual(report.result.code, results.PLAN_HASH_MISSING)

    def test_an_approval_of_the_previous_payload_is_stale(self):
        record = approval(self.hashes, "architecture", payload_sha256="b" * 64)
        report = approvals.validate_approvals(self.contract, [record])
        self.assertEqual(report.result.code, results.STALE_PLAN)

    def test_an_approval_of_the_previous_section_is_stale(self):
        record = approval(self.hashes, "schema", subject_hashes={"schema_sha256": "c" * 64}, resource_ids=["res.customer"])
        report = approvals.validate_approvals(self.contract, [record])
        self.assertEqual(report.result.code, results.STALE_PLAN)
        self.assertIn("approval.section_stale", [issue["code"] for issue in report.result.issues])

    def test_changing_the_payload_invalidates_the_approval(self):
        records = covering_schema_approvals(self.contract, self.hashes)
        self.approve(records)
        self.assertTrue(lifecycle.finalize(self.audit, self.plan).ok)
        changed = copy.deepcopy(self.contract)
        changed["resources"][0]["fields"][0]["required"] = not changed["resources"][0]["fields"][0]["required"]
        C.write_contract(self.audit, changed, C.hashes_of(changed))
        result = lifecycle.finalize(self.audit, self.plan)
        self.assertEqual(result.code, results.STALE_PLAN)

    def test_an_approval_for_another_site_is_rejected(self):
        record = approval(self.hashes, "architecture", site="other.example.test")
        report = approvals.validate_approvals(self.contract, [record])
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertIn("approval.foreign_site", [issue["code"] for issue in report.result.issues])

    def test_an_approval_naming_an_undeclared_operation_is_a_scope_expansion(self):
        record = approval(self.hashes, "destructive", operation_ids=["order.publish"])
        report = approvals.validate_approvals(self.contract, [record])
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertIn("approval.scope_expansion", [issue["code"] for issue in report.result.issues])

    def test_an_approval_naming_an_undeclared_resource_is_a_scope_expansion(self):
        record = approval(self.hashes, "schema", resource_ids=["res.ghost"])
        report = approvals.validate_approvals(self.contract, [record])
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertIn("approval.scope_expansion", [issue["code"] for issue in report.result.issues])

    def test_a_duplicate_approval_is_rejected(self):
        record = approval(self.hashes, "architecture")
        report = approvals.validate_approvals(self.contract, [record, copy.deepcopy(record)])
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertTrue(any("duplicate" in text for text in report.rejected))

    def test_a_malformed_approval_is_rejected(self):
        for change in ({"explicit_approval": False}, {"approved_by": ""}, {"approved_at": "yesterday"},
                       {"statement": "ok"}, {"type": "vibes"}, {"payload_sha256": "xyz"}, {"surprise": 1}):
            record = approval(self.hashes, "architecture")
            record.update(change)
            report = approvals.validate_approvals(self.contract, [record])
            self.assertEqual(report.result.code, results.APPROVAL_REJECTED, change)

    def test_a_destructive_approval_must_name_its_operations(self):
        record = approval(self.hashes, "destructive", resource_ids=["res.order"])
        report = approvals.validate_approvals(self.contract, [record])
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertTrue(any("destructive" in text for text in report.rejected))

    def test_a_schema_approval_with_an_empty_scope_approves_nothing(self):
        record = approval(self.hashes, "schema")
        report = approvals.validate_approvals(self.contract, [record])
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)

    def test_a_defaulted_transition_cannot_be_approved(self):
        with_workflow = copy.deepcopy(self.contract)
        with_workflow["resources"][0]["lifecycle"] = {"status_states": ["new", "shipped"], "initial": "new"}
        with_workflow["roles"] = [
            {"id": "staff", "name": "Staff", "anonymous": False, "principal": "staff", "grants": []}
        ]
        with_workflow["workflows"] = [
            {
                "id": "wf.ship",
                "name": "ship an order",
                "resource": "order",
                "actor": "staff",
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
                        "defaulted": True,
                    }
                ],
                "invariants": [],
            }
        ]
        self.assertTrue(C.validate_contract(with_workflow, self.plan).ok, C.validate_contract(with_workflow, self.plan).issues)
        self.write(with_workflow)
        hashes = C.hashes_of(with_workflow)
        record = approval(hashes, "workflow", workflow_ids=["wf.ship"],
                          subject_hashes={"workflow_sha256": hashes["workflow_sha256"]})
        report = approvals.validate_approvals(with_workflow, [record])
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertIn("approval.defaulted_transition", [issue["code"] for issue in report.result.issues])

    def test_an_empty_approval_set_authorises_nothing(self):
        report = approvals.validate_approvals(self.contract, [])
        self.assertEqual(report.result.code, results.PLAN_HASH_REQUIRED)


class LifecycleTests(AuditCase):
    def test_every_permitted_transition_is_allowed(self):
        chain = list(lifecycle.STATES)
        for current, target in zip(chain, chain[1:]):
            self.assertTrue(lifecycle.transition(current, target).ok, (current, target))
            self.assertTrue(lifecycle.Lifecycle(current).can_advance(target))
            self.assertEqual(lifecycle.Lifecycle(current).advance(target).state, target)

    def test_every_forbidden_transition_is_refused(self):
        for current in lifecycle.STATES:
            for target in lifecycle.STATES:
                if lifecycle.TRANSITIONS.get(current) == target:
                    continue
                if current == target:
                    continue
                report = lifecycle.transition(current, target)
                self.assertEqual(report.code, results.LIFECYCLE_INVALID, (current, target))

    def test_a_skipped_stage_is_refused(self):
        for current, target in (("draft", "preview"), ("validation", "approval"), ("preview", "finalization"),
                                ("approval", "generation"), ("draft", "generation")):
            self.assertEqual(lifecycle.transition(current, target).code, results.LIFECYCLE_INVALID, (current, target))

    def test_the_lifecycle_code_is_in_the_pipeline_vocabulary(self):
        self.assertIn(results.LIFECYCLE_INVALID, pipeline_result.CODES)
        report = lifecycle.transition("draft", "generation")
        self.assertEqual(report.exit_code, pipeline_result.EXIT_CODES["refused"])

    def test_the_state_is_derived_from_artefacts(self):
        self.assertIsNone(lifecycle.derive_state(self.audit, self.plan)[0])
        self.assertEqual(lifecycle.derive_state(self.audit, self.plan)[1].code, results.SCHEMA_INVALID)
        self.write()
        self.assertEqual(lifecycle.derive_state(self.audit, self.plan)[0], "validation")
        lifecycle.render_preview(self.audit, self.plan)
        self.assertEqual(lifecycle.derive_state(self.audit, self.plan)[0], "preview")
        self.approve(covering_schema_approvals(self.contract, C.hashes_of(self.contract)))
        self.assertEqual(lifecycle.derive_state(self.audit, self.plan)[0], "approval")
        self.assertTrue(lifecycle.finalize(self.audit, self.plan).ok)
        self.assertEqual(lifecycle.derive_state(self.audit, self.plan)[0], "finalization")

    def test_a_state_field_in_the_payload_cannot_change_the_state(self):
        self.write()
        stored = json.loads((self.audit / C.CONTRACT_FILE).read_text(encoding="utf-8"))
        stored["lifecycle"] = {"state": "generation"}
        (self.audit / C.CONTRACT_FILE).write_text(json.dumps(stored), encoding="utf-8")
        state, _ = lifecycle.derive_state(self.audit, self.plan)
        self.assertEqual(state, "draft")

    def test_generation_before_finalization_is_refused(self):
        self.validated()
        report = lifecycle.begin_generation(self.audit, self.plan)
        self.assertEqual(report.code, results.LIFECYCLE_INVALID)
        self.assertEqual(report.details["state"], "preview")

    def test_finalization_without_validation_is_refused(self):
        C.write_contract(self.audit, self.contract)
        report = lifecycle.finalize(self.audit, self.plan)
        self.assertEqual(report.code, results.STALE_PLAN)

    def test_finalization_without_a_schema_approval_is_blocked(self):
        self.validated()
        hashes = C.hashes_of(self.contract)
        self.approve([approval(hashes, "architecture")])
        report = lifecycle.finalize(self.audit, self.plan)
        self.assertEqual(report.code, results.MISSING_APPROVED_SCHEMA)
        self.assertEqual(sorted(report.details["uncovered"]["resources"]), ["res.customer", "res.order"])

    def test_finalization_with_a_stale_approval_is_refused(self):
        self.validated()
        hashes = C.hashes_of(self.contract)
        # Written straight to disk: record_approvals would refuse a stale record, and
        # the point is that finalization refuses one it finds there.
        stale = approval(hashes, "schema", resource_ids=["res.customer", "res.order"], payload_sha256="d" * 64)
        (self.audit / C.APPROVALS_FILE).write_text(
            json.dumps({"approval_version": "2.0", "approvals": [stale]}), encoding="utf-8"
        )
        report = lifecycle.finalize(self.audit, self.plan)
        self.assertEqual(report.code, results.STALE_PLAN)

    def test_generation_with_a_tampered_payload_is_refused(self):
        self.validated()
        hashes = C.hashes_of(self.contract)
        self.approve(covering_schema_approvals(self.contract, hashes))
        self.assertTrue(lifecycle.finalize(self.audit, self.plan).ok)
        sealed = json.loads((self.audit / C.SEALED_FILE).read_text(encoding="utf-8"))
        sealed["payload_sha256"] = "e" * 64
        (self.audit / C.SEALED_FILE).write_text(json.dumps(sealed), encoding="utf-8")
        report = lifecycle.begin_generation(self.audit, self.plan)
        self.assertEqual(report.code, results.STALE_PLAN)

    def test_a_sealed_contract_reaches_generation_and_carries_the_seal(self):
        self.validated()
        hashes = C.hashes_of(self.contract)
        self.approve(covering_schema_approvals(self.contract, hashes))
        self.assertTrue(lifecycle.finalize(self.audit, self.plan).ok)
        report = lifecycle.begin_generation(self.audit, self.plan)
        self.assertTrue(report.ok, report.to_dict())
        self.assertEqual(report.details["payload_sha256"], hashes["payload_sha256"])
        self.assertEqual(len(report.details["approval_ids"]), 3)


class EvidenceTests(unittest.TestCase):
    """The ladder: field evidence < write affordance < confirmed < approved."""

    def plan_of(self, inspection_fixture):
        return adapt(build_spec(inspection_fixture))

    def test_a_form_is_an_affordance_not_an_operation(self):
        plan = self.plan_of(site.authoring_form_site())
        analysis = analyze(plan)
        contract = draft.draft_contract(plan, analysis, CLASSIFICATION)
        self.assertEqual(contract["resources"], [])
        self.assertEqual(C.contract_operations(contract), [])
        self.assertTrue(C.validate_contract(contract, plan).ok, C.validate_contract(contract, plan).issues)

    def test_a_product_catalogue_is_not_a_writable_entity(self):
        plan = self.plan_of(site.product_cards_site())
        contract = draft.draft_contract(plan, analyze(plan), CLASSIFICATION)
        self.assertEqual(contract["resources"], [])
        self.assertEqual(C.contract_operations(contract), [])

    def test_navigation_alone_produces_no_resource(self):
        plan = self.plan_of(site.navigation_only_site())
        contract = draft.draft_contract(plan, analyze(plan), CLASSIFICATION)
        self.assertEqual(contract["resources"], [])

    def test_a_write_operation_needs_a_write_access_model(self):
        _, _, contract = dashboard()
        with_operations(contract, "order", ["order.update"], access="none")
        report = C.validate_contract(contract)
        self.assertEqual(report.code, results.SCHEMA_INVALID)
        self.assertIn("operation.access_undeclared", codes(report))

    def test_an_operation_on_an_unknown_resource_is_a_conflict(self):
        plan, _, contract = dashboard()
        with_operations(contract, "order", ["order.update"], access="authenticated", state="unknown")
        report = C.validate_contract(contract, plan)
        self.assertEqual(report.code, results.SCHEMA_CONFLICT)
        self.assertIn("operation.unconfirmed", codes(report))

    def test_a_confirmed_but_unapproved_operation_blocks_finalization(self):
        plan, _, contract = dashboard()
        with_operations(contract, "order", ["order.update"])
        evidence = evidence_for(contract, ["order.update"])
        self.assertTrue(
            C.validate_contract(contract, plan, evidence=evidence).ok,
            C.validate_contract(contract, plan, evidence=evidence).issues,
        )
        hashes = C.hashes_of(contract)
        records = covering_schema_approvals(contract, hashes)
        report = approvals.validate_approvals(contract, records, evidence=evidence)
        self.assertTrue(report.result.ok, report.result.to_dict())
        gaps = approvals.coverage_gaps(contract, report.approvals, evidence)
        self.assertEqual(gaps["unapproved_operations"], ["order.update"])

    def test_an_approved_operation_with_a_bound_approval_is_covered(self):
        plan, _, contract = dashboard()
        with_operations(contract, "order", ["order.update"])
        evidence = evidence_for(contract, ["order.update"])
        self.assertTrue(
            C.validate_contract(contract, plan, evidence=evidence).ok,
            C.validate_contract(contract, plan, evidence=evidence).issues,
        )
        hashes = C.hashes_of(contract)
        records = covering_schema_approvals(contract, hashes)
        records.append(approval(hashes, "ownership", operation_ids=["order.update"]))
        report = approvals.validate_approvals(contract, records, evidence=evidence)
        self.assertTrue(report.result.ok, report.result.to_dict())
        gaps = approvals.coverage_gaps(contract, report.approvals, evidence)
        self.assertEqual(gaps["unapproved_operations"], [])

    def test_a_delete_needs_a_destructive_approval_even_when_named(self):
        plan, _, contract = dashboard()
        with_operations(contract, "order", ["order.delete"])
        evidence = evidence_for(contract, ["order.delete"])
        self.assertTrue(
            C.validate_contract(contract, plan, evidence=evidence).ok,
            C.validate_contract(contract, plan, evidence=evidence).issues,
        )
        hashes = C.hashes_of(contract)
        records = covering_schema_approvals(contract, hashes)
        records.append(approval(hashes, "schema", approval_id="apr-schema-2", resource_ids=["res.order"],
                                operation_ids=["order.delete"]))
        report = approvals.validate_approvals(contract, records, evidence=evidence)
        self.assertTrue(report.result.ok, report.result.to_dict())
        gaps = approvals.coverage_gaps(contract, report.approvals, evidence)
        self.assertEqual(gaps["operations"], ["order.delete"])

    def test_a_declared_integration_needs_an_integration_approval(self):
        _, _, contract = dashboard()
        contract["integration"]["external_services"] = [
            {"kind": "email", "provider": "smtp", "required_secrets": ["SMTP_PASSWORD"]}
        ]
        hashes = C.hashes_of(contract)
        records = covering_schema_approvals(contract, hashes)
        report = approvals.validate_approvals(contract, records)
        self.assertTrue(report.result.ok, report.result.to_dict())
        gaps = approvals.coverage_gaps(contract, report.approvals)
        self.assertEqual(gaps["integrations"], 1)

    def test_an_integration_may_not_carry_its_own_approval_flag(self):
        _, _, contract = dashboard()
        contract["integration"]["external_services"] = [
            {"kind": "email", "provider": "smtp", "required_secrets": [], "approved": True}
        ]
        self.assertIn("contract.payload_approval", codes(C.validate_contract(contract)))


class ResultCodeTests(AuditCase):
    """Each reserved code must come out of a real producer, not a constant."""

    def test_schema_invalid(self):
        broken = copy.deepcopy(self.contract)
        broken["contract_version"] = "0.0"
        self.assertEqual(C.validate_contract(broken).code, results.SCHEMA_INVALID)

    def test_schema_conflict(self):
        broken = copy.deepcopy(self.contract)
        broken["identity"]["plan_sha256"] = "f" * 64
        self.assertEqual(C.validate_contract(broken, self.plan).code, results.SCHEMA_CONFLICT)

    def test_missing_access_model(self):
        broken = copy.deepcopy(self.contract)
        broken["resources"][0]["access"] = {}
        self.assertEqual(C.validate_contract(broken).code, results.MISSING_ACCESS_MODEL)

    def test_plan_hash_missing(self):
        record = approval(C.hashes_of(self.contract), "architecture", plan_sha256="")
        self.assertEqual(
            approvals.validate_approvals(self.contract, [record]).result.code, results.PLAN_HASH_MISSING
        )

    def test_plan_hash_required(self):
        record = approval(C.hashes_of(self.contract), "architecture", plan_sha256="1" * 64)
        self.assertEqual(
            approvals.validate_approvals(self.contract, [record]).result.code, results.PLAN_HASH_REQUIRED
        )

    def test_stale_plan(self):
        record = approval(C.hashes_of(self.contract), "architecture", payload_sha256="2" * 64)
        self.assertEqual(approvals.validate_approvals(self.contract, [record]).result.code, results.STALE_PLAN)

    def test_missing_approved_schema(self):
        self.validated()
        hashes = C.hashes_of(self.contract)
        self.approve([approval(hashes, "schema", resource_ids=["res.order"])])
        self.assertEqual(lifecycle.finalize(self.audit, self.plan).code, results.MISSING_APPROVED_SCHEMA)

    def test_the_seven_reserved_codes_are_pipeline_codes(self):
        self.assertEqual(len(results.RESERVED_CODES), 7)
        for code in results.RESERVED_CODES:
            self.assertIn(code, pipeline_result.CODES, code)
            self.assertIn(code.split(".", 1)[0], pipeline_result.EXIT_CODES, code)

    def test_every_result_carries_an_exit_code(self):
        reports = (
            results.ok("fine"),
            results.blocked("blocked.x", "needs input"),
            results.refused("refused.x", "refused"),
            results.failed("failed.x", "failed"),
        )
        for report, status in zip(reports, ("ok", "blocked", "refused", "failed")):
            self.assertEqual(report.exit_code, pipeline_result.EXIT_CODES[status])


class IntegrationTests(unittest.TestCase):
    def test_full_stack_generation_is_still_refused(self):
        if not MOZILLA_PLAN.exists():
            self.skipTest("the mozilla plan fixture is not present")
        plan = json.loads(MOZILLA_PLAN.read_text(encoding="utf-8"))
        analysis = analyze(plan)
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "full_stack")
        report = authorize(decision, analysis, plan)
        self.assertFalse(report.allowed)
        self.assertEqual(report.code, "refused.full_stack_not_enabled")

    def test_the_fullstack_package_generates_nothing(self):
        """The foundation generates nothing: no writer, no route, no template.

        B2.3.4 added ``fullstack/generation/`` (the sanctioned generator package)
        and B2.3.5 added the two URL-intake seams at this level. The foundation
        modules are unchanged and the seams import no Django/React code, so the
        boundary this test guards is still checked by absence.
        """
        root = Path(__file__).resolve().parent / "fullstack"
        files = sorted(path.name for path in root.iterdir() if path.is_file())
        foundation = {
            "__init__.py",
            "access.py",
            "approvals.py",
            "contract.py",
            "contract.schema.json",
            "draft.py",
            "lifecycle.py",
            "migrate.py",
            "operations.py",
            "results.py",
        }
        self.assertTrue(foundation <= set(files), f"missing foundation module: {foundation - set(files)}")
        # The two seams and their documentation; nothing else may live here.
        self.assertEqual(sorted(set(files) - foundation), ["INTAKE.md", "from_url.py", "intake.py"])
        for module in ("from_url.py", "intake.py"):
            text = (root / module).read_text(encoding="utf-8").lower()
            for marker in ("import django", "from django", "react", "vite"):
                self.assertNotIn(marker, text, f"{module} contains generator code ({marker})")

    def test_the_draft_is_a_projection_of_the_plan_not_a_second_specification(self):
        plan, analysis, contract = dashboard()
        self.assertEqual(contract["identity"]["plan_sha256"], C.plan_hash(plan))
        self.assertEqual(contract["identity"]["plan_id"], plan["source"]["plan_id"])
        self.assertEqual(
            sorted(resource["name"] for resource in contract["resources"]),
            sorted(resource["name"] for resource in plan["resources"]),
        )
        self.assertEqual(contract["provenance"]["evidence_index"], analysis["evidence_index"])

    def test_the_draft_is_deterministic(self):
        plan, analysis, _ = dashboard()
        first = draft.draft_contract(plan, analysis, CLASSIFICATION)
        second = draft.draft_contract(plan, analysis, CLASSIFICATION)
        self.assertEqual(C.payload_hash(first), C.payload_hash(second))

    def test_an_unsurveyed_site_yields_an_empty_but_valid_contract(self):
        plan = adapt(build_spec(site.navigation_only_site()))
        contract = draft.draft_contract(plan, analyze(plan), CLASSIFICATION)
        report = C.validate_contract(contract, plan)
        self.assertTrue(report.ok, report.sorted_issues())
        self.assertEqual(contract["resources"], [])


if __name__ == "__main__":
    unittest.main()
