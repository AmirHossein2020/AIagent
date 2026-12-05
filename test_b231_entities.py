"""Phase B2.3.1 acceptance tests: evidence -> entity -> plan, and nothing further.

Each test class corresponds to one acceptance criterion from the phase brief, and
each asserts on the artifact a later phase would actually consume (a validated
WebsiteSpec, a validated WebsitePlan, or a semantic analysis), not on an internal
helper. Two things are deliberately checked from the *outside*:

* a field without provenance cannot pass validation, and
* nothing inferred becomes a write operation, a route, a permission or a backend.

Recorded fixtures (Dukadoll, Mozilla) are read, never rewritten: the phase may not
fabricate commerce evidence for a storefront, and it may not weaken the Full-Stack
refusal that Mozilla exercises.
"""

import copy
import json
import unittest
from pathlib import Path

from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED
from site_pipeline.gate import authorize
from site_semantics.analyze import analyze
from site_semantics.architecture import decide
from site_semantics_tests import fixtures as semantics_fixtures
from site_spec import build_spec, validate_spec
from site_spec_tests import fixtures as site
from website_plan import adapt
from website_plan.validator import validate_plan

ROOT = Path(__file__).resolve().parent
POSTS_NEW = "https://example.test/posts/new/"
MOZILLA_PLAN = ROOT / "f22_audit" / "mozilla.org" / "plan" / "website_plan.json"


def codes(report):
    return {issue.code for issue in report.issues}


def canonical(payload):
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class AuthoringFormTests(unittest.TestCase):
    """AC1: a recorded authoring form yields one supported, field-backed entity."""

    def setUp(self):
        self.spec = build_spec(site.authoring_form_site())
        self.report = validate_spec(self.spec)

    def test_the_specification_validates(self):
        self.assertTrue(self.report.ok, self.report.issues)

    def test_one_supported_entity_is_inferred(self):
        self.assertEqual([entity["name"] for entity in self.spec["entities"]], ["post"])
        entity = self.spec["entities"][0]
        self.assertEqual(entity["basis"], BASIS_INFERRED)
        self.assertEqual(entity["prefix"], "posts")
        self.assertGreaterEqual(entity["confidence"], 0.5)
        self.assertGreaterEqual(len(entity["independent_groups"]), 2)
        self.assertEqual(entity["routes"], ["/posts/", "/posts/new/"])

    def test_every_field_carries_the_element_it_came_from(self):
        entity = self.spec["entities"][0]
        self.assertEqual([field["name"] for field in entity["fields"]], ["title", "slug", "body"])
        self.assertEqual([field["type"] for field in entity["fields"]], ["str", "str", "str"])
        for field in entity["fields"]:
            self.assertEqual(field["basis"], BASIS_OBSERVED)
            self.assertEqual(field["observed_on"], "page-posts-new")
            self.assertTrue(field["evidence"], field["name"])
            reference = field["evidence"][0]
            self.assertEqual(reference["page"], POSTS_NEW)
            self.assertTrue(reference["ref"])
            self.assertIn(reference["kind"], ("selector", "form"))

    def test_the_form_is_an_affordance_not_an_operation(self):
        entity = self.spec["entities"][0]
        self.assertTrue(entity["write_affordance"]["observed"])
        self.assertEqual(entity["write_affordance"]["basis"], BASIS_OBSERVED)
        self.assertIn("never submitted", entity["write_affordance"]["note"])
        self.assertEqual(
            entity["crud_evidence"], {"list": True, "create": False, "edit": False, "delete": False}
        )


class ProductCardTests(unittest.TestCase):
    """AC2: forty repeated product cards are a catalogue view, not forty records."""

    def setUp(self):
        self.spec = build_spec(site.product_cards_site())

    def test_the_cards_are_recorded_as_a_collection(self):
        page = self.spec["pages"][0]
        self.assertEqual([item["item_count"] for item in page["collections"]], [40])

    def test_forty_cards_create_no_entity(self):
        self.assertEqual(self.spec["entities"], [])
        self.assertTrue(validate_spec(self.spec).ok, validate_spec(self.spec).issues)

    def test_forty_cards_create_no_resource(self):
        plan = adapt(self.spec)
        self.assertEqual(plan["resources"], [])
        self.assertEqual(plan["resource_evidence"], {})
        self.assertEqual(plan["project"]["project_type"], "frontend_only")


class NavigationOnlyTests(unittest.TestCase):
    """AC3: navigation alone never implies a record kind."""

    def test_navigation_only_produces_no_entity(self):
        spec = build_spec(site.navigation_only_site())
        self.assertEqual(spec["entities"], [])
        self.assertTrue(validate_spec(spec).ok, validate_spec(spec).issues)
        plan = adapt(spec)
        self.assertEqual(plan["resources"], [])


class FieldProvenanceTests(unittest.TestCase):
    """AC4: a field with no valid evidence basis cannot pass validation."""

    def setUp(self):
        self.spec = build_spec(site.authoring_form_site())

    def _corrupted(self):
        return copy.deepcopy(self.spec)

    def test_observed_field_without_evidence_is_rejected(self):
        spec = self._corrupted()
        spec["entities"][0]["fields"][0]["evidence"] = []
        report = validate_spec(spec)
        self.assertFalse(report.ok)
        self.assertIn("entity.observed_without_evidence", codes(report))

    def test_field_without_a_basis_is_rejected(self):
        spec = self._corrupted()
        del spec["entities"][0]["fields"][0]["basis"]
        report = validate_spec(spec)
        self.assertFalse(report.ok)
        self.assertIn("entity.field_basis", codes(report))

    def test_evidence_on_an_undeclared_page_is_rejected(self):
        spec = self._corrupted()
        spec["entities"][0]["fields"][0]["evidence"][0]["page"] = "https://invented.test/"
        report = validate_spec(spec)
        self.assertFalse(report.ok)
        self.assertIn("evidence.unknown_page", codes(report))

    def test_evidence_with_an_unknown_kind_is_rejected(self):
        spec = self._corrupted()
        spec["entities"][0]["fields"][0]["evidence"][0]["kind"] = "vibes"
        report = validate_spec(spec)
        self.assertFalse(report.ok)
        self.assertIn("evidence.unknown_kind", codes(report))

    def test_duplicate_field_and_entity_names_are_rejected(self):
        spec = self._corrupted()
        spec["entities"][0]["fields"].append(dict(spec["entities"][0]["fields"][0]))
        spec["entities"].append(dict(spec["entities"][0], fields=[]))
        report = validate_spec(spec)
        self.assertFalse(report.ok)
        self.assertIn("entity.duplicate_field", codes(report))
        self.assertIn("entity.duplicate_name", codes(report))

    def test_a_field_on_an_undeclared_page_is_rejected(self):
        spec = self._corrupted()
        spec["entities"][0]["page_ids"] = ["page-invented"]
        report = validate_spec(spec)
        self.assertFalse(report.ok)
        self.assertIn("ref.entity_page_unknown", codes(report))


class NoWriteOrAccessGenerationTests(unittest.TestCase):
    """AC5: inferred entities never become operations, routes, permissions or a backend."""

    def setUp(self):
        self.spec = build_spec(site.authoring_form_site())

    def test_a_spec_cannot_claim_a_write_operation(self):
        spec = copy.deepcopy(self.spec)
        spec["entities"][0]["write_evidence"] = {"create": True, "edit": False, "delete": False}
        report = validate_spec(spec)
        self.assertFalse(report.ok)
        self.assertIn("entity.write_operation_unsupported", codes(report))

    def test_a_spec_cannot_declare_permissions_or_routes(self):
        for key, value in (("permissions", ["post.create"]), ("operations", ["post.create"]), ("api_routes", ["/api/posts/"])):
            spec = copy.deepcopy(self.spec)
            spec["entities"][0][key] = value
            report = validate_spec(spec)
            self.assertFalse(report.ok, key)
            self.assertIn("entity.operation_claim", codes(report), key)

    def test_the_plan_projects_fields_but_no_backend(self):
        plan = adapt(self.spec)
        self.assertTrue(validate_plan(plan, self.spec).ok, validate_plan(plan, self.spec).issues)
        self.assertEqual(plan["resources"], [])
        self.assertEqual(plan["resource_evidence"], {})
        self.assertEqual(plan["project"]["project_type"], "frontend_only")
        self.assertFalse(plan["capabilities"]["requires_data_backend"])

        entry = plan["unmapped_entities"]["post"]
        self.assertEqual(entry["mapped_fields"], ["title", "slug", "body"])
        self.assertEqual(entry["evidence_level"], "field_evidence")
        self.assertIn("no create/update/delete evidence", entry["reason"])
        self.assertTrue(entry["write_affordance"]["observed"])
        self.assertEqual(entry["source_pages"], ["page-posts", "page-posts-new"])

    def test_the_plan_declares_no_write_vocabulary(self):
        plan = adapt(self.spec)
        for forbidden in ("operations", "api_routes", "permissions", "access", "access_model"):
            self.assertNotIn(forbidden, plan)
            for resource in plan["resources"]:
                self.assertNotIn(forbidden, resource)
            for evidence in plan["resource_evidence"].values():
                self.assertNotIn(forbidden, evidence)


class DeterminismTests(unittest.TestCase):
    """AC6: identical evidence gives byte-identical entities; changed evidence moves the field."""

    def test_two_builds_are_byte_identical(self):
        first = canonical(build_spec(site.authoring_form_site())["entities"])
        second = canonical(build_spec(site.authoring_form_site())["entities"])
        self.assertEqual(first, second)

    def test_crawl_order_does_not_change_the_entities(self):
        inspection = site.authoring_form_site()
        shuffled = copy.deepcopy(inspection)
        shuffled["pages"].reverse()
        self.assertEqual(canonical(build_spec(shuffled)["entities"]), canonical(build_spec(inspection)["entities"]))

    def test_changing_one_control_changes_only_that_field(self):
        inspection = copy.deepcopy(site.authoring_form_site())
        editor = next(
            page["forms"][0] for page in inspection["pages"] if page.get("url") == POSTS_NEW
        )
        editor["controls"] = [control for control in editor["controls"] if control["name"] != "slug"]
        editor["control_count"] = len(editor["controls"])
        entity = build_spec(inspection)["entities"][0]
        self.assertEqual([field["name"] for field in entity["fields"]], ["title", "body"])

    def test_removing_the_authoring_form_removes_the_fields_not_the_entity(self):
        inspection = copy.deepcopy(site.authoring_form_site())
        for page in inspection["pages"]:
            if page.get("url") == POSTS_NEW:
                page["forms"] = []
                page["controls"] = []
        entities = build_spec(inspection)["entities"]
        self.assertEqual([entity["name"] for entity in entities], ["post"])
        self.assertEqual(entities[0]["fields"], [])
        self.assertFalse(entities[0]["write_affordance"]["observed"])


class DukadollRegressionTests(unittest.TestCase):
    """AC7: the retained storefront keeps its safety outcome, with nothing invented."""

    def setUp(self):
        self.plan = semantics_fixtures.load("dukadoll")
        if self.plan is None:
            self.skipTest("the retained dukadoll plan is not present in this checkout")

    def test_the_retained_plan_is_read_only(self):
        # The fixture is a recording: this phase neither rewrites it nor adds a
        # resource to it. (Its result.json records a robots.txt refusal, so no live
        # crawl is attempted or claimed here.)
        self.assertEqual(self.plan.get("resources"), [])
        self.assertNotIn("entities", self.plan)

    def test_no_writable_entity_or_backend_is_fabricated(self):
        analysis = analyze(self.plan)
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "frontend_only")
        self.assertEqual(decision["backend_scope"]["resources"], [])
        for entity in analysis["entities"]:
            self.assertFalse(any(entity["write_evidence"].values()), entity["name"])
            self.assertEqual(entity["fields"], [], entity["name"])
            self.assertFalse(entity["write_affordance"]["observed"], entity["name"])

    def test_a_cart_or_checkout_is_not_claimed_from_visual_classification(self):
        analysis = analyze(self.plan)
        for capability in analysis["capabilities"]:
            if capability["id"] in ("cap.persistent_cart", "cap.order_creation", "cap.payment_processing"):
                self.assertNotEqual(capability["classification"], "OBSERVED", capability["id"])


class FullStackGateTests(unittest.TestCase):
    """AC8: the established refusal still fires at the same gate step."""

    def setUp(self):
        if not MOZILLA_PLAN.exists():
            self.skipTest("the mozilla plan fixture is not present")
        self.plan = json.loads(MOZILLA_PLAN.read_text(encoding="utf-8"))
        self.analysis = analyze(self.plan)
        self.decision = decide(self.analysis)

    def test_the_decision_is_still_full_stack(self):
        self.assertEqual(self.decision["architecture"], "full_stack")
        self.assertEqual(self.decision["required_capabilities"], ["cap.inventory_management"])

    def test_the_gate_still_refuses_full_stack_generation(self):
        gate = authorize(self.decision, self.analysis, self.plan)
        self.assertFalse(gate.allowed)
        self.assertEqual(gate.code, "refused.full_stack_not_enabled")

    def test_no_fullstack_generator_exists(self):
        import importlib.util

        self.assertIsNone(importlib.util.find_spec("site_pipeline.fullstack"))


if __name__ == "__main__":
    unittest.main()
