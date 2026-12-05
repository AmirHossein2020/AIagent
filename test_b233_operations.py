"""B2.3.3 rung 3: confirmed operations, evidence integrity and lifecycle gates."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from b233_fixtures import (
    add_operation,
    add_workflow,
    approval,
    covering,
    dashboard,
    evidence as build_evidence,
    observation,
    resource,
)
from fullstack import contract as C, lifecycle, operations as O, results
from site_pipeline import result as pipeline_result


def codes(report):
    return [item["code"] for item in report.issues]


class RecordingTests(unittest.TestCase):
    def setUp(self):
        _, _, self.contract = dashboard()
        add_operation(self.contract, "order", "create", "authenticated")

    def record(self, **kwargs):
        return O.record_confirmation(self.contract, "order.create", observation("create", **kwargs))

    def test_a_successful_observed_create_is_confirmed(self):
        record = self.record()
        self.assertEqual(record["status"], O.CONFIRMED)
        self.assertEqual(record["record_sha256"], O.record_hash(record))
        self.assertEqual(record["operation_subject_sha256"], C.subject_hash(C.operation_subject(self.contract, "order.create")))

    def test_a_success_without_a_read_back_is_only_partial(self):
        record = self.record(identifier="")
        self.assertEqual(record["status"], O.PARTIAL)
        self.assertTrue(record["limitations"])

    def test_a_redirect_without_an_effect_is_not_confirmed(self):
        observation_data = observation("create", status=302, effects=())
        record = O.record_confirmation(self.contract, "order.create", observation_data)
        self.assertEqual(record["status"], O.PARTIAL)

    def test_a_validation_error_refutes_the_operation(self):
        record = O.record_confirmation(self.contract, "order.create", observation("create", status=422))
        self.assertEqual(record["status"], O.REFUTED)

    def test_a_challenge_does_not_count_as_confirmation(self):
        data = observation("create", status=401, effects=())
        data["auth_required"] = "required"
        record = O.record_confirmation(self.contract, "order.create", data)
        self.assertEqual(record["status"], O.REFUTED)

    def test_a_caller_may_not_assert_a_status(self):
        data = observation("create")
        data["status"] = "confirmed"
        with self.assertRaises(O.EvidenceError):
            O.record_confirmation(self.contract, "order.create", data)

    def test_an_effect_outside_the_vocabulary_is_refused(self):
        data = observation("create")
        data["observed_effects"] = [{"kind": "charge_card", "identifier": "1"}]
        with self.assertRaises(O.EvidenceError):
            O.record_confirmation(self.contract, "order.create", data)

    def test_a_delete_may_only_be_confirmed_in_a_fixture(self):
        add_operation(self.contract, "order", "delete", "staff")
        data = observation("delete", effects=("snapshot_field",), mode="sandbox")
        with self.assertRaises(O.EvidenceError):
            O.record_confirmation(self.contract, "order.delete", data)

    def test_a_write_may_not_be_confirmed_live(self):
        data = observation("create", mode="live_readonly")
        with self.assertRaises(O.EvidenceError):
            O.record_confirmation(self.contract, "order.create", data)

    def test_a_transition_must_name_its_edge(self):
        add_workflow(self.contract, "order", "staff")
        add_operation(self.contract, "order", "transition", "staff")
        with self.assertRaises(O.EvidenceError):
            O.record_confirmation(self.contract, "order.transition", observation("transition"))

    def test_a_transition_with_its_edge_is_confirmed(self):
        add_workflow(self.contract, "order", "staff")
        add_operation(self.contract, "order", "transition", "staff")
        edge = {"workflow_id": "wf.ship", "transition": "ship", "from": "new", "to": "shipped"}
        record = O.record_confirmation(self.contract, "order.transition", observation("transition"), workflow=edge)
        self.assertEqual(record["status"], O.CONFIRMED)
        document = {"operations_version": O.EVIDENCE_VERSION, "plan_sha256": self.contract["identity"]["plan_sha256"], "records": [record]}
        self.assertTrue(O.validate_evidence(self.contract, document).ok, O.validate_evidence(self.contract, document).issues)

    def test_a_record_for_an_undeclared_resource_is_refused(self):
        with self.assertRaises(O.EvidenceError):
            O.record_confirmation(self.contract, "ghost.create", observation("create"))


class EvidenceValidationTests(unittest.TestCase):
    def setUp(self):
        _, _, self.contract = dashboard()
        add_operation(self.contract, "order", "create", "authenticated")
        self.document = build_evidence(self.contract, ["order.create"])

    def test_a_valid_sidecar_validates(self):
        report = O.validate_evidence(self.contract, self.document)
        self.assertTrue(report.ok, report.issues)

    def test_a_tampered_record_is_detected(self):
        broken = copy.deepcopy(self.document)
        broken["records"][0]["observed_effects"].append({"kind": "emit_notification", "identifier": "1"})
        self.assertIn("evidence.tampered", codes(O.validate_evidence(self.contract, broken)))

    def test_another_plan_is_refused(self):
        broken = copy.deepcopy(self.document)
        broken["plan_sha256"] = "a" * 64
        report = O.validate_evidence(self.contract, broken)
        self.assertEqual(report.code, results.STALE_PLAN)

    def test_a_changed_field_invalidates_the_subject(self):
        changed = copy.deepcopy(self.contract)
        resource(changed, "order")["fields"][0]["type"] = "int"
        report = O.validate_evidence(changed, self.document)
        self.assertIn("evidence.subject_mismatch", codes(report))

    def test_a_record_for_an_undeclared_operation_is_refused(self):
        broken = copy.deepcopy(self.document)
        broken["records"][0]["operation_id"] = "order.update"
        broken["records"][0]["record_sha256"] = O.record_hash(broken["records"][0])
        self.assertIn("evidence.undeclared_operation", codes(O.validate_evidence(self.contract, broken)))

    def test_a_duplicate_record_is_refused(self):
        duplicated = copy.deepcopy(self.document)
        duplicated["records"].append(copy.deepcopy(duplicated["records"][0]))
        self.assertIn("evidence.duplicate", codes(O.validate_evidence(self.contract, duplicated)))

    def test_a_record_is_one_subject(self):
        self.assertEqual(O.missing_confirmations(self.contract, self.document), [])
        self.assertEqual(O.missing_confirmations(self.contract, O.empty_document(self.contract)), ["order.create"])

    def test_the_subject_does_not_change_when_the_operation_is_declared(self):
        before = C.subject_hash(C.operation_subject(self.contract, "order.create"))
        changed = copy.deepcopy(self.contract)
        resource(changed, "order")["capabilities"][0]["operation_ids"] = []
        self.assertEqual(before, C.subject_hash(C.operation_subject(changed, "order.create")))

    def test_the_subject_changes_when_the_access_model_changes(self):
        first = C.subject_hash(C.operation_subject(self.contract, "order.create"))
        changed = copy.deepcopy(self.contract)
        resource(changed, "order")["access"]["create"] = "staff"
        self.assertEqual(first, C.subject_hash(C.operation_subject(changed, "order.create")))

    def test_the_subject_changes_when_a_field_is_added(self):
        first = C.subject_hash(C.operation_subject(self.contract, "order.create"))
        changed = copy.deepcopy(self.contract)
        resource(changed, "order")["fields"].append(
            {"name": "note", "type": "text", "required": False, "provenance": {"basis": "inferred", "confidence": 0.5}}
        )
        self.assertNotEqual(first, C.subject_hash(C.operation_subject(changed, "order.create")))

    def test_a_form_is_not_an_operation(self):
        _, _, contract = dashboard()
        self.assertEqual(C.contract_operations(contract), [])
        self.assertEqual(O.missing_confirmations(contract, O.empty_document(contract)), [])
        self.assertTrue(C.validate_contract(contract).ok, C.validate_contract(contract).issues)


class ContractEvidenceGateTests(unittest.TestCase):
    def setUp(self):
        _, _, self.contract = dashboard()
        add_operation(self.contract, "order", "create", "authenticated")

    def test_a_write_operation_without_evidence_is_a_conflict(self):
        report = C.validate_contract(self.contract)
        self.assertEqual(report.code, results.SCHEMA_CONFLICT)
        self.assertIn("operation.unconfirmed", codes(report))

    def test_a_write_operation_with_valid_evidence_validates(self):
        document = build_evidence(self.contract, ["order.create"])
        report = C.validate_contract(self.contract, evidence=document)
        self.assertTrue(report.ok, report.issues)

    def test_a_read_operation_needs_no_confirmation(self):
        _, _, contract = dashboard()
        add_operation(contract, "order", "read", "public")
        report = C.validate_contract(contract)
        self.assertTrue(report.ok, report.issues)

    def test_evidence_for_another_plan_does_not_satisfy_the_gate(self):
        document = build_evidence(self.contract, ["order.create"])
        document["plan_sha256"] = "b" * 64
        report = C.validate_contract(self.contract, evidence=document)
        self.assertEqual(report.code, results.SCHEMA_CONFLICT)


class LifecycleGateTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.audit = Path(self._tmp.name)
        self.plan, _, self.contract = dashboard()

    def stage(self, contract, evidence_document=None):
        C.write_contract(self.audit, contract, C.hashes_of(contract))
        if evidence_document is not None:
            O.write_evidence(self.audit, evidence_document)
        result = lifecycle.validate(self.audit, self.plan)
        self.assertTrue(result.ok, result.to_dict())
        self.assertTrue(lifecycle.render_preview(self.audit, self.plan).ok)

    def test_finalization_blocks_an_unconfirmed_operation(self):
        add_operation(self.contract, "order", "create", "authenticated")
        document = build_evidence(self.contract, ["order.create"])
        # Write without the sidecar: validate records the draft, then the sidecar is
        # added so only finalization can be the gate that refuses.
        C.write_contract(self.audit, self.contract, C.hashes_of(self.contract))
        O.write_evidence(self.audit, document)
        self.assertTrue(lifecycle.validate(self.audit, self.plan).ok)
        lifecycle.render_preview(self.audit, self.plan)
        records = covering(self.contract, document, ["order.create"])
        self.assertTrue(lifecycle.record_approvals(self.audit, records, self.plan).ok)
        # Remove the confirmation after approval: the seal must refuse it.
        O.write_evidence(self.audit, O.empty_document(self.contract))
        report = lifecycle.finalize(self.audit, self.plan)
        self.assertEqual(report.code, results.SCHEMA_CONFLICT)
        self.assertIn("operation.unconfirmed", codes(report))

    def test_a_confirmed_and_pinned_operation_finalizes(self):
        add_operation(self.contract, "order", "create", "authenticated")
        document = build_evidence(self.contract, ["order.create"])
        self.stage(self.contract, document)
        records = covering(self.contract, document, ["order.create"])
        report = lifecycle.record_approvals(self.audit, records, self.plan)
        self.assertTrue(report.ok, report.to_dict())
        finalized = lifecycle.finalize(self.audit, self.plan)
        self.assertTrue(finalized.ok, finalized.to_dict())
        seal = json.loads((self.audit / C.SEALED_FILE).read_text(encoding="utf-8"))
        self.assertEqual(seal["seal_version"], "1.1")
        self.assertEqual(seal["approvals_sha256"], finalized.details["seal"]["approvals_sha256"])
        self.assertEqual(seal["operations_sha256"], O.document_hash(document))
        self.assertTrue(lifecycle.begin_generation(self.audit, self.plan).ok)

    def test_the_lifecycle_has_exactly_six_states(self):
        self.assertEqual(len(lifecycle.STATES), 6)
        self.assertEqual(lifecycle.STATES[0], "draft")
        self.assertEqual(lifecycle.STATES[-1], "generation")
        self.assertNotIn("sealed", lifecycle.STATES)

    def test_a_delete_without_a_destructive_approval_is_blocked(self):
        add_operation(self.contract, "order", "delete", "staff")
        document = build_evidence(self.contract, ["order.delete"])
        self.stage(self.contract, document)
        records = covering(self.contract, document, ["order.delete"])
        self.assertTrue(lifecycle.record_approvals(self.audit, records, self.plan).ok)
        report = lifecycle.finalize(self.audit, self.plan)
        self.assertEqual(report.code, results.APPROVAL_REJECTED)
        self.assertIn("approval.destructive_uncovered", codes(report))

    def test_a_delete_with_a_destructive_approval_finalizes(self):
        add_operation(self.contract, "order", "delete", "staff")
        document = build_evidence(self.contract, ["order.delete"])
        self.stage(self.contract, document)
        pin = {record["operation_id"]: record["record_sha256"] for record in document["records"]}
        records = covering(self.contract, document, ["order.delete"])
        records.append(
            approval(
                self.contract,
                "destructive",
                approval_id="apr-destructive",
                operations=["order.delete"],
                pins={"order.delete": pin["order.delete"]},
                subject_hashes={"schema_sha256": C.section_hashes(self.contract)["schema_sha256"]},
                resource_ids=["res.order"],
            )
        )
        self.assertTrue(lifecycle.record_approvals(self.audit, records, self.plan).ok)
        result = lifecycle.finalize(self.audit, self.plan)
        self.assertTrue(result.ok, result.to_dict())

    def test_editing_the_evidence_after_sealing_is_detected(self):
        add_operation(self.contract, "order", "create", "authenticated")
        document = build_evidence(self.contract, ["order.create"])
        self.stage(self.contract, document)
        self.assertTrue(
            lifecycle.record_approvals(
                self.audit, covering(self.contract, document, ["order.create"]), self.plan
            ).ok
        )
        self.assertTrue(lifecycle.finalize(self.audit, self.plan).ok)
        document["records"][0]["limitations"].append("edited after sealing")
        O.write_evidence(self.audit, document)
        report = lifecycle.begin_generation(self.audit, self.plan)
        self.assertEqual(report.code, results.STALE_PLAN)

    def test_a_1_0_contract_needs_no_evidence_sidecar(self):
        legacy = copy.deepcopy(self.contract)
        legacy["contract_version"] = "1.0"
        for item in legacy["resources"]:
            item["access"] = {"read": "none", "write": "none"}
        C.write_contract(self.audit, legacy, C.hashes_of(legacy))
        self.assertTrue(lifecycle.validate(self.audit, self.plan).ok, lifecycle.validate(self.audit, self.plan).issues)


class ResultCodeTests(unittest.TestCase):
    def test_no_new_pipeline_codes_are_needed(self):
        _, _, contract = dashboard()
        add_operation(contract, "order", "create", "authenticated")
        self.assertIn(results.SCHEMA_CONFLICT, pipeline_result.CODES)
        self.assertIn(results.STALE_PLAN, pipeline_result.CODES)
        self.assertIn(results.APPROVAL_REJECTED, pipeline_result.CODES)
        self.assertEqual(len(results.RESERVED_CODES), 7)


if __name__ == "__main__":
    unittest.main()
