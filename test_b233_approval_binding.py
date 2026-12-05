"""B2.3.3 rung 4: approvals pin confirmed operations, and the seal pins approvals."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from b233_fixtures import add_operation, approval, covering, dashboard, evidence as build_evidence
from fullstack import approvals, contract as C, lifecycle, operations as O, results


def codes(report):
    return [item["code"] for item in report.issues]


class BindingTests(unittest.TestCase):
    def setUp(self):
        _, _, self.contract = dashboard()
        add_operation(self.contract, "order", "create", "authenticated")
        self.document = build_evidence(self.contract, ["order.create"])
        self.pin = self.document["records"][0]["record_sha256"]

    def pins(self, **overrides):
        return {"order.create": self.pin}

    def test_an_approval_pinning_a_confirmed_record_is_valid(self):
        record = approval(self.contract, "schema", resource_ids=["res.order"], operations=["order.create"], pins=self.pins())
        report = approvals.validate_approvals(self.contract, [record], evidence=self.document)
        self.assertTrue(report.result.ok, report.result.to_dict())

    def test_a_pin_without_a_record_is_rejected(self):
        record = approval(
            self.contract,
            "schema",
            resource_ids=["res.order"],
            operations=["order.create"],
            pins={"order.create": "f" * 64},
        )
        report = approvals.validate_approvals(self.contract, [record], evidence=self.document)
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertIn("approval.evidence_missing", codes(report.result))

    def test_a_pin_to_an_unconfirmed_record_is_rejected(self):
        partial = copy.deepcopy(self.document)
        partial["records"][0]["status"] = "partial"
        partial["records"][0]["record_sha256"] = O.record_hash(partial["records"][0])
        record = approval(
            self.contract,
            "schema",
            resource_ids=["res.order"],
            operations=["order.create"],
            pins={"order.create": partial["records"][0]["record_sha256"]},
        )
        report = approvals.validate_approvals(self.contract, [record], evidence=partial)
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertIn("approval.evidence_unconfirmed", codes(report.result))

    def test_a_pin_to_another_subject_is_stale(self):
        foreign = copy.deepcopy(self.document)
        foreign["records"][0]["operation_subject_sha256"] = "0" * 64
        foreign["records"][0]["record_sha256"] = O.record_hash(foreign["records"][0])
        record = approval(
            self.contract,
            "schema",
            resource_ids=["res.order"],
            operations=["order.create"],
            pins={"order.create": foreign["records"][0]["record_sha256"]},
        )
        report = approvals.validate_approvals(self.contract, [record], evidence=foreign)
        self.assertEqual(report.result.code, results.STALE_PLAN)
        self.assertIn("approval.evidence_stale", codes(report.result))

    def test_a_destructive_approval_must_pin_each_operation(self):
        add_operation(self.contract, "order", "delete", "staff")
        document = build_evidence(self.contract, ["order.delete"])
        record = approval(
            self.contract,
            "destructive",
            resource_ids=["res.order"],
            operations=["order.delete"],
            pins={},
            subject_hashes={"schema_sha256": C.section_hashes(self.contract)["schema_sha256"]},
        )
        report = approvals.validate_approvals(self.contract, [record], evidence=document)
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)
        self.assertTrue(any("not pinned" in text for text in report.rejected))

    def test_a_destructive_approval_with_its_pin_is_valid(self):
        add_operation(self.contract, "order", "delete", "staff")
        document = build_evidence(self.contract, ["order.delete"])
        digest = document["records"][0]["record_sha256"]
        record = approval(
            self.contract,
            "destructive",
            resource_ids=["res.order"],
            operations=["order.delete"],
            pins={"order.delete": digest},
            subject_hashes={"schema_sha256": C.section_hashes(self.contract)["schema_sha256"]},
        )
        report = approvals.validate_approvals(self.contract, [record], evidence=document)
        self.assertTrue(report.result.ok, report.result.to_dict())

    def test_a_schema_approval_cannot_substitute_for_a_destructive_one(self):
        add_operation(self.contract, "order", "delete", "staff")
        document = build_evidence(self.contract, ["order.delete"])
        digest = document["records"][0]["record_sha256"]
        record = approval(
            self.contract,
            "schema",
            resource_ids=["res.order"],
            operations=["order.delete"],
            pins={"order.delete": digest},
            subject_hashes={"schema_sha256": C.section_hashes(self.contract)["schema_sha256"]},
        )
        validated = approvals.validate_approvals(self.contract, [record], evidence=document)
        self.assertTrue(validated.result.ok, validated.result.to_dict())
        gaps = approvals.coverage_gaps(self.contract, validated.approvals, document)
        self.assertEqual(gaps["operations"], ["order.delete"])

    def test_a_2_0_approval_still_validates_but_cannot_pin(self):
        legacy = approval(
            self.contract,
            "schema",
            resource_ids=["res.order"],
            operations=["order.create"],
        )
        legacy["approval_version"] = "2.0"
        del legacy["operation_confirmations"]
        report = approvals.validate_approvals(self.contract, [legacy], evidence=self.document)
        self.assertTrue(report.result.ok, report.result.to_dict())
        gaps = approvals.coverage_gaps(self.contract, report.approvals, self.document)
        self.assertEqual(gaps["unpinned_operations"], ["order.create"])

    def test_a_future_approval_version_is_rejected(self):
        record = approval(self.contract, "schema", resource_ids=["res.order"])
        record["approval_version"] = "3.0"
        report = approvals.validate_approvals(self.contract, [record], evidence=self.document)
        self.assertEqual(report.result.code, results.APPROVAL_REJECTED)


class SealTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.audit = Path(self._tmp.name)
        self.plan, _, self.contract = dashboard()
        add_operation(self.contract, "order", "create", "authenticated")
        self.document = build_evidence(self.contract, ["order.create"])
        C.write_contract(self.audit, self.contract, C.hashes_of(self.contract))
        O.write_evidence(self.audit, self.document)
        self.records = covering(self.contract, self.document, ["order.create"])
        self.assertTrue(lifecycle.validate(self.audit, self.plan).ok)
        self.assertTrue(lifecycle.render_preview(self.audit, self.plan).ok)
        self.assertTrue(lifecycle.record_approvals(self.audit, self.records, self.plan).ok)
        result = lifecycle.finalize(self.audit, self.plan)
        self.assertTrue(result.ok, result.to_dict())

    def _write_approvals(self, records):
        (self.audit / C.APPROVALS_FILE).write_text(
            json.dumps({"approval_version": "2.1", "approvals": records}, indent=2), encoding="utf-8"
        )

    def test_the_seal_binds_the_approval_content(self):
        seal = json.loads((self.audit / C.SEALED_FILE).read_text(encoding="utf-8"))
        self.assertEqual(seal["approvals_sha256"], approvals.approvals_sha256(self.records))
        self.assertEqual(seal["operations_sha256"], O.document_hash(self.document))

    def test_adding_an_approval_after_sealing_is_detected(self):
        extra = approval(self.contract, "architecture", approval_id="apr-extra")
        self._write_approvals(self.records + [extra])
        self.assertEqual(lifecycle.begin_generation(self.audit, self.plan).code, results.STALE_PLAN)
        self.assertNotEqual(lifecycle.derive_state(self.audit, self.plan)[0], "finalization")

    def test_removing_an_approval_after_sealing_is_detected(self):
        self._write_approvals(self.records[:-1])
        self.assertEqual(lifecycle.begin_generation(self.audit, self.plan).code, results.STALE_PLAN)

    def test_replacing_an_approval_after_sealing_is_detected(self):
        changed = copy.deepcopy(self.records)
        changed[0]["statement"] = "A replacement statement that was never approved."
        self._write_approvals(changed)
        self.assertEqual(lifecycle.begin_generation(self.audit, self.plan).code, results.STALE_PLAN)

    def test_a_foreign_approval_is_not_bound_to_the_plan(self):
        foreign = copy.deepcopy(self.records)
        for record in foreign:
            record["plan_sha256"] = "a" * 64
        report = approvals.validate_approvals(self.contract, foreign, evidence=self.document)
        self.assertEqual(report.result.code, results.PLAN_HASH_REQUIRED)

    def test_a_stale_payload_is_refused(self):
        stale = copy.deepcopy(self.records)
        stale[0]["payload_sha256"] = "b" * 64
        report = approvals.validate_approvals(self.contract, stale, evidence=self.document)
        self.assertEqual(report.result.code, results.STALE_PLAN)

    def test_a_stale_section_hash_is_refused(self):
        stale = copy.deepcopy(self.records)
        for record in stale:
            if record.get("subject_hashes"):
                record["subject_hashes"] = {"schema_sha256": "c" * 64}
                break
        report = approvals.validate_approvals(self.contract, stale, evidence=self.document)
        self.assertEqual(report.result.code, results.STALE_PLAN)
        self.assertIn("approval.section_stale", codes(report.result))

    def test_replacing_the_approval_file_with_a_different_version_is_detected(self):
        changed = copy.deepcopy(self.records)
        changed[0]["approval_version"] = "2.0"
        self._write_approvals(changed)
        self.assertEqual(lifecycle.begin_generation(self.audit, self.plan).code, results.STALE_PLAN)


class HashTests(unittest.TestCase):
    def test_approvals_sha256_is_order_insensitive(self):
        _, _, contract = dashboard()
        first = approval(contract, "architecture", approval_id="apr-a")
        second = approval(contract, "authentication", approval_id="apr-b", subject_hashes={"access_sha256": C.section_hashes(contract)["access_sha256"]})
        self.assertEqual(
            approvals.approvals_sha256([first, second]),
            approvals.approvals_sha256([second, first]),
        )

    def test_a_changed_record_changes_the_set_hash(self):
        _, _, contract = dashboard()
        record = approval(contract, "architecture")
        before = approvals.approvals_sha256([record])
        changed = copy.deepcopy(record)
        changed["statement"] = "A different statement of the same approval."
        self.assertNotEqual(before, approvals.approvals_sha256([changed]))


if __name__ == "__main__":
    unittest.main()
