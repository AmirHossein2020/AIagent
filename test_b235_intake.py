"""B2.3.5 intake tests: URL → contract, refusals and approval binding.

Deterministic: every plan here is a recorded artifact (the real python.org and
books.toscrape.com plans shipped with the pipeline, and the controlled editorial
fixture). No network and no browser are used, so a failure is a defect in the
integration and never a flaky site.
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import b235_fixtures as F
from fullstack import contract as C
from fullstack import intake, lifecycle, results
from fullstack.from_url import url_to_application

ROOT = Path(__file__).resolve().parent
PLANS = {
    "python": ROOT / "f22_audit" / "python.org" / "plan" / "website_plan.json",
    "books": ROOT / "f23_audit" / "books.toscrape.com" / "plan" / "website_plan.json",
}
OPERATIONS = ("post.read", "post.create", "post.transition")


def observation(verb, *, status=200, effect="", auth="required", workflow=False, mode="fixture"):
    effects = [effect] if effect else []
    return {
        "mode": mode,
        "origin": "http://127.0.0.1:9999",
        "started_at": "2026-11-30T12:00:00+00:00",
        "request": {"method": "GET" if verb == "read" else "POST", "path": "/api/posts/", "fields": ["title"]},
        "response": {"status": status, "location": "", "excerpt": ""},
        "expected_effects": effects,
        "observed_effects": (
            [{"kind": effect, "path": "/api/posts/", "identifier": "1", "detail": "unit"}] if effect else []
        ),
        "auth_required": auth,
        "confidence": 0.9,
        "validation": {"status": status, "errors": []},
        "idempotency": {"tested": False, "second_effect": "unknown"},
        "reversal": {"performed": False, "result": "not_applicable"},
        "limitations": [],
    }


def entry(operation_id, **kwargs):
    verb = operation_id.partition(".")[2]
    workflow = (
        {"workflow_id": "wf.publish", "transition": "publish", "from": "draft", "to": "published"}
        if verb == "transition"
        else None
    )
    if kwargs.pop("workflow", True) is False:
        workflow = None
    return {
        "operation_id": operation_id,
        "observation": observation(verb, **kwargs),
        "workflow": workflow,
    }


def observations():
    return [
        entry("post.read", effect="", mode="live_readonly"),
        entry("post.create", status=201, effect="create_record"),
        entry("post.transition", status=200, effect="update_status", auth="staff"),
    ]


class IntakeCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="b235-intake-")
        self.root = Path(self.temporary.name)
        self.audit = self.root / "audit"
        self.plan_path = F.plan_file(self.root)

    def tearDown(self):
        self.temporary.cleanup()

    def draft(self, **overrides):
        options = dict(plan_path=self.plan_path, audit_dir=self.audit, facts=F.facts(), operations=observations())
        options.update(overrides)
        return intake.draft(**options)

    def codes(self, result):
        return {issue["code"] for issue in result.sorted_issues()}


class RoutingTests(IntakeCase):
    """The architecture decision, not the intake, decides what may be drafted."""

    def test_a_static_site_is_not_drafted_at_all(self):
        outcome = intake.draft(plan_path=PLANS["python"], audit_dir=self.audit)
        self.assertFalse(outcome.ok)
        self.assertEqual(outcome.result.code, "refused.route_architecture_mismatch")
        self.assertEqual(outcome.result.details["route"], "static_reconstruction")
        self.assertEqual(C.read_contract(self.audit), None, "a static route wrote a contract")
        self.assertFalse((self.audit / "app_contract.operations.json").exists())

    def test_a_commerce_catalogue_stops_for_owner_input(self):
        outcome = intake.draft(plan_path=PLANS["books"], audit_dir=self.audit)
        self.assertFalse(outcome.ok)
        self.assertEqual(outcome.result.code, "blocked.needs_user_input")
        self.assertIn("cap.add_to_cart", outcome.result.details["capabilities"])
        self.assertIn("cap.catalog_routes", outcome.result.details["capabilities"])
        self.assertIsNone(C.read_contract(self.audit))
        # The unknowns are reported, not turned into a checkout.
        self.assertTrue(
            any(item["capability"] == "cap.payment_processing" for item in outcome.result.details["unknowns"])
        )

    def test_a_full_stack_decision_without_operations_is_refused(self):
        outcome = intake.draft(plan_path=self.plan_path, audit_dir=self.audit)
        self.assertFalse(outcome.ok)
        self.assertIn("intake.no_operations", self.codes(outcome.result))
        self.assertIsNone(C.read_contract(self.audit))


class LiveInspectionBoundaryTests(unittest.TestCase):
    """Why the controlled fixture is supplied as a recorded plan, not a URL."""

    def test_a_loopback_url_is_refused_before_any_request(self):
        from site_inspection.urls import UrlGuard

        verdict = UrlGuard().check("http://127.0.0.1:8792/")
        self.assertFalse(verdict.allowed, "the SSRF guard must refuse a loopback reference")
        self.assertTrue(verdict.reason)


class DraftingTests(IntakeCase):
    def test_a_confirmed_write_and_facts_produce_a_validated_contract(self):
        outcome = self.draft()
        self.assertTrue(outcome.ok, outcome.result.to_dict())
        self.assertEqual(outcome.state, "preview")
        contract = C.read_contract(self.audit)
        self.assertEqual(contract["contract_version"], "1.1")
        self.assertEqual(C.contract_operations(contract), sorted(OPERATIONS))
        self.assertEqual(contract["identity"]["plan_sha256"], C.plan_hash(F.functional_plan()))
        post = [item for item in contract["resources"] if item["name"] == "post"][0]
        self.assertEqual(post["access"]["create"], "authenticated")
        self.assertEqual(post["access"]["delete"], "none")
        self.assertEqual(post["ownership"]["kind"], "tenant_owner")
        self.assertEqual(post["lifecycle"], {"status_states": ["draft", "published"], "initial": "draft"})
        self.assertIn("status", {field["name"] for field in post["fields"]})

    def test_every_field_keeps_its_provenance(self):
        outcome = self.draft()
        self.assertTrue(outcome.ok, outcome.result.to_dict())
        post = [item for item in outcome.contract["resources"] if item["name"] == "post"][0]
        for field in post["fields"]:
            self.assertIn("provenance", field)
            basis = field["provenance"]["basis"]
            self.assertIn(basis, ("observed", "inferred"))
            if basis == "inferred":
                self.assertIn("confidence", field["provenance"])
        observed = [field for field in post["fields"] if field["provenance"]["basis"] == "observed"]
        self.assertTrue(observed, "no field kept the observation that produced it")
        for field in observed:
            self.assertTrue(field["provenance"]["evidence"], field["name"])

    def test_the_preview_proposes_approvals_and_grants_none(self):
        outcome = self.draft()
        self.assertTrue(outcome.ok, outcome.result.to_dict())
        preview = json.loads((self.audit / "approval_requests.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(item["type"] for item in preview["requires_approval"]),
            ["architecture", "authentication", "integration", "schema"],
        )
        self.assertEqual(preview["payload_sha256"], C.payload_hash(outcome.contract))
        self.assertFalse((self.audit / "app_contract.approvals.json").exists(), "the intake approved itself")
        self.assertFalse((self.audit / "app_contract.sealed.json").exists(), "the intake sealed itself")

    def test_a_write_with_undeclared_access_is_refused(self):
        facts = F.facts()
        facts["resources"]["post"]["access"]["create"] = "none"
        outcome = self.draft(facts=facts)
        self.assertFalse(outcome.ok)
        self.assertIn("intake.operation_access_undeclared", self.codes(outcome.result))

    def test_an_unconfirmed_write_is_not_declared(self):
        operations = [entry("post.create", status=500, effect="create_record")]
        outcome = intake.draft(
            plan_path=self.plan_path, audit_dir=self.audit, facts=F.facts(), operations=operations
        )
        self.assertFalse(outcome.ok)
        self.assertIn("intake.observation_unconfirmed", self.codes(outcome.result))

    def test_a_fact_cannot_invent_a_resource(self):
        facts = F.facts()
        facts["resources"]["invoice"] = {"access": {"read": "authenticated"}}
        outcome = self.draft(facts=facts)
        self.assertFalse(outcome.ok)
        self.assertIn("intake.unknown_resource", self.codes(outcome.result))

    def test_an_unknown_fact_key_is_refused(self):
        facts = F.facts()
        facts["resources"]["post"]["permissions"] = {"read": "public"}
        outcome = self.draft(facts=facts)
        self.assertFalse(outcome.ok)
        self.assertIn("intake.unknown_key", self.codes(outcome.result))


class ApprovalTests(IntakeCase):
    def test_finalize_without_approvals_is_blocked(self):
        outcome = self.draft()
        self.assertTrue(outcome.ok, outcome.result.to_dict())
        sealed = lifecycle.finalize(self.audit)
        self.assertFalse(sealed.ok)
        self.assertEqual(sealed.status, "blocked")
        self.assertFalse((self.audit / "app_contract.sealed.json").exists())

    def test_a_payload_edit_after_approval_is_stale(self):
        outcome = self.draft()
        self.assertTrue(outcome.ok, outcome.result.to_dict())
        records = F.approvals_for(outcome.contract, outcome.evidence)
        self.assertTrue(lifecycle.record_approvals(self.audit, records).ok)
        contract = C.read_contract(self.audit)
        contract["resources"][0]["fields"].append(
            {"name": "extra", "type": "str", "required": False, "provenance": {"basis": "inferred", "confidence": 0.5}}
        )
        C.write_contract(self.audit, contract, C.hashes_of(contract))
        final = lifecycle.finalize(self.audit)
        self.assertFalse(final.ok)
        # The edit both widens the plan and stales the hashes; either refusal is
        # correct, and neither may be a success.
        self.assertIn(final.code, (results.STALE_PLAN, results.SCHEMA_CONFLICT))

    def test_changed_access_invalidates_the_access_approval(self):
        outcome = self.draft()
        records = F.approvals_for(outcome.contract, outcome.evidence)
        self.assertTrue(lifecycle.record_approvals(self.audit, records).ok)
        contract = C.read_contract(self.audit)
        contract["resources"][0]["access"]["read"] = "public"
        C.write_contract(self.audit, contract, C.hashes_of(contract))
        final = lifecycle.finalize(self.audit)
        self.assertFalse(final.ok)
        self.assertEqual(final.code, results.STALE_PLAN)

    def test_changed_evidence_invalidates_the_pin(self):
        outcome = self.draft()
        records = F.approvals_for(outcome.contract, outcome.evidence)
        self.assertTrue(lifecycle.record_approvals(self.audit, records).ok)
        from fullstack import operations as O

        document = O.read_evidence(self.audit)
        document["records"][0]["confidence"] = 0.2
        O.write_evidence(self.audit, document)
        final = lifecycle.finalize(self.audit)
        self.assertFalse(final.ok)

    def test_a_tampered_approval_scope_is_rejected(self):
        outcome = self.draft()
        records = F.approvals_for(outcome.contract, outcome.evidence)
        records[2]["resource_ids"] = ["res.other"]
        recorded = lifecycle.record_approvals(self.audit, records)
        self.assertFalse(recorded.ok)


class FromUrlTests(IntakeCase):
    def test_an_unapproved_contract_does_not_generate(self):
        target = self.root / "project"
        result = url_to_application(
            plan_path=self.plan_path,
            audit_dir=self.audit,
            target=target,
            facts=F.facts(),
            observations=observations(),
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.code, results.MISSING_APPROVED_SCHEMA)
        self.assertFalse(target.exists(), "a blocked run published a project")
        self.assertTrue(result.details["requests"])

    def test_a_static_plan_is_refused_before_generation(self):
        target = self.root / "project"
        result = url_to_application(
            plan_path=PLANS["python"], audit_dir=self.audit, target=target, facts=None, observations=None
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "refused.route_architecture_mismatch")
        self.assertFalse(target.exists())

    def test_an_approved_contract_seals_and_generates(self):
        drafted = self.draft()
        self.assertTrue(drafted.ok, drafted.result.to_dict())
        approvals = F.approvals_for(drafted.contract, drafted.evidence)
        result = url_to_application(
            plan_path=self.plan_path,
            audit_dir=self.audit,
            target=None,
            facts=F.facts(),
            observations=observations(),
            owner_approvals=approvals,
        )
        self.assertTrue(result.ok, result.to_dict())
        seal = json.loads((self.audit / "app_contract.sealed.json").read_text(encoding="utf-8"))
        self.assertEqual(seal["payload_sha256"], C.payload_hash(drafted.contract))

    def test_the_generator_re_verifies_the_seal(self):
        drafted = self.draft()
        approvals = F.approvals_for(drafted.contract, drafted.evidence)
        target = self.root / "project"
        result = url_to_application(
            plan_path=self.plan_path,
            audit_dir=self.audit,
            target=target,
            facts=F.facts(),
            observations=observations(),
            owner_approvals=approvals,
        )
        self.assertTrue(result.ok, result.to_dict())
        self.assertTrue((target / "backend" / "manage.py").is_file())
        # A second run at the same target is refused, never overwritten.
        again = url_to_application(
            plan_path=self.plan_path,
            audit_dir=self.audit,
            target=target,
            facts=F.facts(),
            observations=observations(),
            owner_approvals=approvals,
        )
        self.assertFalse(again.ok)
        self.assertIn("already exists", again.message.lower())


if __name__ == "__main__":
    unittest.main()
