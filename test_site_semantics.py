"""Tests for the Phase B1 semantic analysis core.

The suite is deliberately fixture-driven: the recorded inspections in this
repository are the input, so a detector that only works on invented pages would
fail here. Two fixtures are synthetic and labelled as such (booking, thin), and
one is derived from a recording (POST search, contradicted commerce).
"""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from site_semantics import (
    ESSENTIAL_PRODUCT_REQUIREMENT,
    OBSERVED,
    STRONGLY_INFERRED,
    UNKNOWN_UNSUPPORTED,
    analyze,
    assumptions,
    decide,
    decision_to_json,
    generation_gate,
    to_json,
    validate_decision,
    validate_semantics,
    write_artifacts,
)
from site_semantics import entities as entity_module
from site_semantics import signals as signal_catalogue
from site_semantics.analyze import AnalysisError
from site_semantics.assumptions import Assumption, AssumptionLedger
from site_semantics.evidence import EvidenceError, EvidenceIndex
from site_semantics_tests import fixtures as fx


def capability(analysis, capability_id):
    for item in analysis.get("capabilities") or []:
        if item["id"] == capability_id:
            return item
    return None


def entity(analysis, name):
    for item in analysis.get("entities") or []:
        if item["name"] == name:
            return item
    return None


def ledger(*entries):
    return assumptions.load(list(entries))


def analysed(plan, *entries):
    ledger_ = ledger(*entries)
    analysis = analyze(plan, ledger=ledger_)
    report = validate_semantics(analysis, plan)
    return analysis, report, ledger_


def workspace():
    """A scratch directory on D: when it exists, so C: is not filled."""
    root = Path("D:/") if Path("D:/").exists() else None
    return Path(tempfile.mkdtemp(prefix="semantics-", dir=str(root) if root else None))


class DukadollTests(unittest.TestCase):
    """The recorded storefront: products and prices, but no basket evidence."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")
        self.analysis, self.report, _ = analysed(self.plan)

    def test_analysis_validates(self):
        self.assertTrue(self.report.ok, self.report.to_dict()["issues"][:3])
        self.assertEqual(self.analysis["semantics_version"], "1.0")

    def test_detects_the_product_family(self):
        product = entity(self.analysis, "product")
        self.assertIsNotNone(product, "the /products family should yield a product candidate")
        self.assertEqual(product["classification"], STRONGLY_INFERRED)
        self.assertIn("/products/dolls", product["routes"])
        self.assertGreaterEqual(len(product["signal_groups"]), 2)

    def test_detects_a_purchase_affordance_without_claiming_a_basket(self):
        commerce = capability(self.analysis, "cap.commerce_entry")
        self.assertIsNotNone(commerce)
        self.assertEqual(commerce["classification"], OBSERVED)
        self.assertEqual(commerce["confidence"], 1.0)
        self.assertTrue(commerce["evidence"])
        # The Persian "let's go shopping" control is the evidence; no English
        # basket label exists on this site.
        index = self.analysis["evidence_index"]
        matched = " ".join(
            [index[identifier].get("excerpt", "") for identifier in commerce["evidence"]]
            + [match for signal in commerce["signals"] for match in signal.get("matches") or []]
        )
        self.assertIn("خرید", matched)

    def test_persistent_cart_is_not_observed(self):
        cart = capability(self.analysis, "cap.persistent_cart")
        self.assertIsNotNone(cart)
        self.assertEqual(cart["classification"], ESSENTIAL_PRODUCT_REQUIREMENT)
        self.assertNotEqual(cart["classification"], OBSERVED)
        self.assertEqual(cart["assumption_status"], "unapproved")
        self.assertLessEqual(cart["confidence"], 0.5)

    def test_incomplete_inspection_is_explicit(self):
        sufficiency = self.analysis["inspection_sufficiency"]
        self.assertEqual(sufficiency["status"], "partial")
        self.assertGreaterEqual(sufficiency["pages_skipped"], 90)
        self.assertFalse(sufficiency["negative_conclusion_allowed"])
        inconclusive = [entry for entry in self.analysis["unknown_ledger"] if not entry["conclusive"]]
        self.assertTrue(inconclusive)
        self.assertTrue(any("Absence is not concluded" in entry["explanation"] for entry in inconclusive))

    def test_observed_confidence_is_not_discounted_by_coverage(self):
        commerce = capability(self.analysis, "cap.commerce_entry")
        self.assertEqual(commerce["confidence"], 1.0)

    def test_no_backend_without_approved_assumptions(self):
        decision = decide(self.analysis)
        self.assertEqual(decision["architecture"], "frontend_only")
        self.assertEqual(decision["decision_state"], "needs_user_input")
        self.assertEqual(decision["required_capabilities"], [])
        self.assertEqual(decision["backend_scope"]["resources"], [])
        # B1.1: a blocked decision exposes no executable route at all.
        self.assertFalse(decision["executable"])
        self.assertEqual(decision["generation_route"], "")
        self.assertTrue(decision["generation_conditions"])
        self.assertIn("assumption", decision["blocking_reason"])
        self.assertTrue(validate_decision(decision, self.analysis, self.plan).ok)


class AssumptionTests(unittest.TestCase):
    """Approval is scoped, explicit and never inferred."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def test_cart_approval_permits_a_bounded_backend(self):
        analysis, report, _ = analysed(self.plan, fx.cart_assumption())
        self.assertTrue(report.ok, report.to_dict()["issues"][:3])
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "full_stack")
        self.assertEqual(decision["decision_state"], "decided")
        self.assertEqual(decision["rule_id"], "R1_COMMERCE_TRANSACTION")
        self.assertEqual(
            decision["required_capabilities"],
            ["cap.order_creation", "cap.persistent_cart"],
        )
        self.assertEqual(decision["backend_scope"]["resources"], ["order", "order_line"])
        self.assertTrue(decision["backend_scope"]["bounded"])
        self.assertEqual(decision["assumptions"], ["ASM-CART-01"])
        self.assertTrue(validate_decision(decision, analysis, self.plan).ok)

    def test_payment_and_shipping_are_not_authorised_by_cart_approval(self):
        analysis, _report, _ = analysed(self.plan, fx.cart_assumption())
        decision = decide(analysis)
        required = decision["required_capabilities"]
        self.assertNotIn("cap.payment_processing", required)
        self.assertNotIn("cap.shipping_integration", required)
        for capability_id in ("cap.payment_processing", "cap.shipping_integration"):
            item = capability(analysis, capability_id)
            self.assertIsNotNone(item)
            self.assertIn(item["assumption_status"], ("unapproved", "unsupported"))
            self.assertEqual(item["classification"], UNKNOWN_UNSUPPORTED)
        excluded = " ".join(decision["backend_scope"]["explicitly_excluded"]).lower()
        self.assertIn("payment", excluded)
        self.assertIn("shipping", excluded)
        self.assertEqual(decision["backend_scope"]["resources"], ["order", "order_line"])

    def test_payment_needs_its_own_approval(self):
        analysis, _report, _ = analysed(self.plan, fx.payment_assumption())
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "full_stack")
        self.assertEqual(decision["rule_id"], "R7_PAYMENT_APPROVED")
        self.assertEqual(decision["required_capabilities"], ["cap.payment_processing"])
        self.assertEqual(decision["backend_scope"]["resources"], ["payment"])

    def test_assumption_without_explicit_approval_is_rejected(self):
        entries = [fx.cart_assumption(explicit_approval=False)]
        ledger_ = assumptions.load(entries)
        self.assertEqual(ledger_.assumptions, [])
        self.assertTrue(ledger_.rejected)
        analysis = analyze(self.plan, ledger=ledger_)
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "frontend_only")
        self.assertEqual(decision["decision_state"], "needs_user_input")

    def test_assumption_without_timestamp_is_rejected(self):
        ledger_ = assumptions.load([fx.cart_assumption(approved_at="")])
        self.assertEqual(ledger_.assumptions, [])
        self.assertTrue(any("timestamp" in item for item in ledger_.rejected))

    def test_assumption_cannot_name_an_unknown_capability(self):
        ledger_ = assumptions.load(
            [fx.cart_assumption(permitted_capabilities=["cap.become_sentient"])]
        )
        self.assertEqual(ledger_.assumptions, [])
        self.assertTrue(any("unknown capability" in item for item in ledger_.rejected))


class BookingTests(unittest.TestCase):
    """An availability control is not a reservation."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.booking_plan()

    def test_availability_affordance_is_observed(self):
        analysis, report, _ = analysed(self.plan)
        self.assertTrue(report.ok, report.to_dict()["issues"][:3])
        query = capability(analysis, "cap.availability_query")
        self.assertIsNotNone(query)
        self.assertEqual(query["classification"], OBSERVED)

    def test_reservation_persistence_is_only_a_requirement(self):
        analysis, _report, _ = analysed(self.plan)
        reservation = capability(analysis, "cap.reservation_persistence")
        self.assertIsNotNone(reservation)
        self.assertEqual(reservation["classification"], ESSENTIAL_PRODUCT_REQUIREMENT)
        self.assertEqual(reservation["assumption_status"], "unapproved")
        rules = capability(analysis, "cap.availability_rules")
        self.assertEqual(rules["classification"], UNKNOWN_UNSUPPORTED)

    def test_unapproved_booking_is_blocked_not_faked(self):
        analysis, _report, _ = analysed(self.plan)
        decision = decide(analysis)
        self.assertEqual(decision["decision_state"], "needs_user_input")
        self.assertEqual(decision["architecture"], "frontend_only")
        self.assertEqual(decision["required_capabilities"], [])
        self.assertIn("reservation", decision["blocking_reason"])

    def test_demo_requires_an_explicit_flag(self):
        analysis, _report, _ = analysed(self.plan)
        demo = decide(analysis, allow_demo=True)
        self.assertEqual(demo["architecture"], "frontend_only")
        self.assertEqual(demo["decision_state"], "provisional")
        self.assertTrue(demo["demo"])
        self.assertEqual(demo["required_capabilities"], [])
        self.assertFalse(demo["executable"])
        self.assertEqual(demo["generation_route"], "")

    def test_approved_reservation_bounds_a_backend(self):
        analysis, report, _ = analysed(self.plan, fx.reservation_assumption())
        self.assertTrue(report.ok, report.to_dict()["issues"][:3])
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "full_stack")
        self.assertEqual(decision["rule_id"], "R3_RESERVATION_WRITES")
        self.assertEqual(decision["required_capabilities"], ["cap.reservation_persistence"])
        self.assertEqual(decision["backend_scope"]["resources"], ["reservation"])

    def test_workflow_marks_the_unvisited_step(self):
        analysis, _report, _ = analysed(self.plan)
        booking = next(item for item in analysis["workflows"] if item["id"] == "wf.booking")
        self.assertEqual(booking["status"], "partial")
        self.assertNotEqual(booking["classification"], OBSERVED)


class StaticSiteTests(unittest.TestCase):
    """Read-only references stay frontend-only, with no invented storage."""

    def _assert_frontend_only(self, key):
        plan = fx.require(self, key)
        analysis, report, _ = analysed(plan)
        self.assertTrue(report.ok, f"{key}: {report.to_dict()['issues'][:2]}")
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "frontend_only", key)
        self.assertEqual(decision["decision_state"], "decided", key)
        self.assertEqual(decision["required_capabilities"], [], key)
        self.assertEqual(decision["backend_scope"]["resources"], [], key)
        for item in analysis["entities"]:
            self.assertFalse(any(item["write_evidence"].values()), key)
        return analysis

    def test_blog_is_frontend_only(self):
        analysis = self._assert_frontend_only("blog")
        self.assertTrue(analysis["intent"]["editorial"])

    def test_documentation_is_frontend_only(self):
        self._assert_frontend_only("docs")

    def test_marketing_is_frontend_only(self):
        self._assert_frontend_only("marketing")


class SearchPostTests(unittest.TestCase):
    """A POST search form is a search, never a write."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.search_post_plan()

    def setUp(self):
        if self.plan is None:
            self.skipTest("the docs plan fixture is not present")

    def test_post_search_is_observed_as_search(self):
        analysis, report, _ = analysed(self.plan)
        self.assertTrue(report.ok, report.to_dict()["issues"][:2])
        self.assertTrue(any(form["method"] == "POST" for page in self.plan["pages"] for form in page.get("forms") or []))
        search = capability(analysis, "cap.search")
        self.assertIsNotNone(search)
        self.assertEqual(search["classification"], OBSERVED)

    def test_post_search_creates_no_write_evidence(self):
        analysis, _report, _ = analysed(self.plan)
        self.assertIsNone(capability(analysis, "cap.inventory_management"))
        for item in analysis["entities"]:
            self.assertFalse(any(item["write_evidence"].values()))
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "frontend_only")
        self.assertEqual(decision["decision_state"], "decided")


class InsufficientEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.plan = fx.incomplete_plan()

    def test_thin_inspection_is_insufficient_or_partial(self):
        analysis, report, _ = analysed(self.plan)
        self.assertTrue(report.ok, report.to_dict()["issues"][:2])
        sufficiency = analysis["inspection_sufficiency"]
        self.assertNotEqual(sufficiency["status"], "sufficient")
        self.assertFalse(sufficiency["negative_conclusion_allowed"])

    def test_thin_inspection_never_becomes_a_backend(self):
        analysis, _report, _ = analysed(self.plan)
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "frontend_only")
        self.assertIn(decision["decision_state"], ("needs_user_input", "provisional"))

    def test_absent_capabilities_are_inconclusive(self):
        analysis, _report, _ = analysed(self.plan)
        entries = {entry["capability"]: entry for entry in analysis["unknown_ledger"]}
        self.assertIn("cap.cms_authoring", entries)
        self.assertFalse(entries["cap.cms_authoring"]["conclusive"])


class ContradictionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = fx.contradicted_plan()

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def test_both_signals_are_retained_and_explained(self):
        analysis, report, _ = analysed(self.plan)
        self.assertTrue(report.ok, report.to_dict()["issues"][:3])
        self.assertTrue(analysis["intent"]["commerce"])
        self.assertTrue(analysis["intent"]["editorial"])
        self.assertTrue(any("editorial" in counter for counter in analysis["counters"]))
        commerce = capability(analysis, "cap.commerce_entry")
        self.assertTrue(commerce["counters"])
        # The commerce finding is not erased by the conflicting evidence.
        self.assertEqual(commerce["classification"], OBSERVED)


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def test_unknown_evidence_kind_is_rejected(self):
        index = EvidenceIndex(self.plan)
        page_id = self.plan["pages"][0]["id"]
        with self.assertRaises(EvidenceError):
            index.add("network", "GET /api/cart", page_id)

    def test_undeclared_page_is_rejected(self):
        index = EvidenceIndex(self.plan)
        with self.assertRaises(EvidenceError):
            index.add("page", "https://dukadoll.com/", "page-not-declared")

    def test_empty_ref_is_rejected(self):
        index = EvidenceIndex(self.plan)
        with self.assertRaises(EvidenceError):
            index.add("selector", "   ", self.plan["pages"][0]["id"])

    def test_every_citation_resolves_to_the_plan(self):
        analysis, report, _ = analysed(self.plan)
        self.assertTrue(report.ok)
        declared = {page["id"]: page["url"] for page in self.plan["pages"]}
        for identifier, reference in analysis["evidence_index"].items():
            self.assertIn(reference["page_id"], declared, identifier)
            self.assertEqual(reference["page"], declared[reference["page_id"]], identifier)


class ValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def _analysis(self):
        analysis, report, _ = analysed(self.plan)
        self.assertTrue(report.ok)
        return copy.deepcopy(analysis)

    def test_tampered_evidence_is_rejected(self):
        analysis = self._analysis()
        first = analysis["capabilities"][0]["evidence"][0]
        analysis["evidence_index"][first]["kind"] = "network"
        report = validate_semantics(analysis, self.plan)
        self.assertIn("evidence.unknown_kind", report.summary())

    def test_unsupported_entity_field_type_is_rejected(self):
        analysis = self._analysis()
        analysis["entities"][0]["fields"].append({"name": "metadata", "type": "json", "required": False})
        report = validate_semantics(analysis, self.plan)
        self.assertIn("entity.field", report.summary())

    def test_reserved_entity_field_name_is_rejected(self):
        analysis = self._analysis()
        analysis["entities"][0]["fields"].append({"name": "id", "type": "int", "required": False})
        report = validate_semantics(analysis, self.plan)
        self.assertIn("entity.field", report.summary())

    def test_single_group_inference_is_rejected(self):
        analysis = self._analysis()
        for item in analysis["capabilities"]:
            if item["classification"] == STRONGLY_INFERRED:
                item["signal_groups"] = item["signal_groups"][:1]
                break
        else:
            self.skipTest("no strongly inferred capability in this fixture")
        report = validate_semantics(analysis, self.plan)
        self.assertIn("finding.single_signal_inference", report.summary())

    def test_observed_without_evidence_is_rejected(self):
        analysis = self._analysis()
        for item in analysis["capabilities"]:
            if item["classification"] == OBSERVED:
                item["evidence"] = []
                break
        else:
            self.skipTest("no observed capability in this fixture")
        report = validate_semantics(analysis, self.plan)
        self.assertIn("finding.observed_without_evidence", report.summary())

    def test_observed_confidence_cannot_be_discounted(self):
        analysis = self._analysis()
        for item in analysis["capabilities"]:
            if item["classification"] == OBSERVED:
                item["confidence"] = 0.4
                break
        report = validate_semantics(analysis, self.plan)
        self.assertIn("confidence.observed_discounted", report.summary())

    def test_conclusive_absence_from_partial_crawl_is_rejected(self):
        analysis = self._analysis()
        self.assertFalse(analysis["inspection_sufficiency"]["negative_conclusion_allowed"])
        for entry in analysis["unknown_ledger"]:
            entry["conclusive"] = True
        report = validate_semantics(analysis, self.plan)
        self.assertIn("unknown.conclusive_from_partial_crawl", report.summary())

    def test_approved_capability_must_be_permitted_by_its_assumption(self):
        analysis, report, _ = analysed(self.plan, fx.cart_assumption())
        self.assertTrue(report.ok)
        tampered = copy.deepcopy(analysis)
        payment = capability(tampered, "cap.payment_processing")
        payment["assumption_status"] = "approved"
        payment["assumption_id"] = "ASM-CART-01"
        report = validate_semantics(tampered, self.plan)
        self.assertIn("capability.approval_not_scoped", report.summary())

    def test_unknown_capability_cannot_be_required(self):
        analysis = self._analysis()
        decision = decide(analysis)
        tampered = copy.deepcopy(decision)
        tampered["architecture"] = "full_stack"
        tampered["decision_state"] = "decided"
        tampered["generation_route"] = "full_stack_website"
        tampered["backend_scope"]["resources"] = ["order"]
        tampered["required_capabilities"] = ["cap.payment_processing"]
        report = validate_decision(tampered, analysis, self.plan)
        self.assertIn("required.unsupported_capability", report.summary())

    def test_unapproved_requirement_cannot_authorise_a_backend(self):
        analysis = self._analysis()
        tampered = copy.deepcopy(decide(analysis))
        tampered["architecture"] = "full_stack"
        tampered["decision_state"] = "decided"
        tampered["generation_route"] = "full_stack_website"
        tampered["backend_scope"]["resources"] = ["order"]
        tampered["required_capabilities"] = ["cap.persistent_cart"]
        report = validate_decision(tampered, analysis, self.plan)
        self.assertIn("required.unapproved_requirement", report.summary())

    def test_full_stack_needs_bounded_resources(self):
        analysis, _report, _ = analysed(self.plan, fx.cart_assumption())
        decision = copy.deepcopy(decide(analysis))
        decision["backend_scope"]["resources"] = []
        report = validate_decision(decision, analysis, self.plan)
        self.assertIn("scope.empty", report.summary())

    def test_blocked_decision_cannot_require_capabilities(self):
        analysis = self._analysis()
        decision = copy.deepcopy(decide(analysis))
        self.assertEqual(decision["decision_state"], "needs_user_input")
        decision["required_capabilities"] = ["cap.persistent_cart"]
        report = validate_decision(decision, analysis, self.plan)
        self.assertIn("decision.blocked_requires", report.summary())

    def test_frontend_only_decision_cannot_declare_resources(self):
        analysis = self._analysis()
        decision = copy.deepcopy(decide(analysis))
        decision["backend_scope"]["resources"] = ["order"]
        report = validate_decision(decision, analysis, self.plan)
        self.assertIn("scope.static_with_resources", report.summary())


class DeterminismTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def test_identical_input_produces_byte_identical_analysis(self):
        first, _report, _ = analysed(self.plan)
        second, _report2, _ = analysed(self.plan)
        self.assertEqual(to_json(first), to_json(second))
        self.assertEqual(decision_to_json(decide(first)), decision_to_json(decide(second)))

    def test_written_artifacts_are_byte_identical_across_runs(self):
        analysis, _report, _ = analysed(self.plan)
        decision = decide(analysis)
        first = workspace()
        second = workspace()
        written_first = write_artifacts(analysis, decision, first)
        written_second = write_artifacts(analysis, decision, second)
        self.assertEqual(sorted(written_first), sorted(written_second))
        for name in written_first:
            self.assertEqual(
                (first / name).read_bytes(),
                (second / name).read_bytes(),
                f"{name} differs between two runs of one plan",
            )
        payload = json.loads((first / "decision.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["architecture"], decision["architecture"])


# Codes that mean "the generation gate was evaluated and refused".
GATING_CODES = {
    "decision.blocked_route",
    "decision.provisional_route",
    "decision.generation_route",
    "decision.executable_without_route",
    "decision.decided_not_executable",
    "decision.blocked_executable",
    "decision.provisional_executable",
    "decision.route_unknown",
}


def add_nav(plan, label, route="/cart"):
    mutated = copy.deepcopy(plan)
    page_id = mutated["pages"][0]["id"]
    mutated.setdefault("navigation", {}).setdefault("primary", []).append(
        {"label": label, "route": route, "target": route, "page_id": page_id}
    )
    return mutated


def add_button(plan, label):
    mutated = copy.deepcopy(plan)
    page = mutated["pages"][0]
    page.setdefault("interactions", {}).setdefault("candidates", []).append(
        {"label": label, "css": ".probe", "kind": "button", "visible": True}
    )
    return mutated


class GenerationGatingTests(unittest.TestCase):
    """B1.1/D1: only a `decided` artefact may expose an executable route."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")
        cls.analysis = analyze(cls.plan) if cls.plan is not None else None
        cls.blocked = decide(cls.analysis) if cls.analysis is not None else None

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def test_blocked_decision_exposes_no_route_and_no_execution(self):
        self.assertEqual(self.blocked["decision_state"], "needs_user_input")
        self.assertEqual(self.blocked["generation_route"], "")
        self.assertFalse(self.blocked["executable"])
        self.assertTrue(self.blocked["generation_conditions"])
        gate = generation_gate(self.blocked)
        self.assertFalse(gate["allowed"])
        self.assertEqual(gate["route"], "")
        self.assertTrue(gate["reasons"])

    def test_gate_refuses_a_blocked_decision_with_a_forged_static_route(self):
        forged = dict(self.blocked, generation_route="static_reconstruction", executable=True)
        self.assertFalse(generation_gate(forged)["allowed"])
        report = validate_decision(forged, self.analysis, self.plan)
        self.assertIn("decision.blocked_route", report.summary())
        self.assertIn("decision.blocked_executable", report.summary())

    def test_gate_refuses_a_blocked_decision_promoted_to_full_stack(self):
        forged = dict(
            self.blocked,
            architecture="full_stack",
            generation_route="full_stack_website",
            executable=True,
            required_capabilities=["cap.persistent_cart"],
        )
        codes = validate_decision(forged, self.analysis, self.plan).summary()
        self.assertIn("decision.blocked_architecture", codes)
        self.assertIn("decision.blocked_route", codes)

    def test_frontend_only_is_not_permission_when_the_decision_is_blocked(self):
        # The two states share an architecture but must not share a route.
        blocked = generation_gate(self.blocked)
        self.assertEqual(self.blocked["architecture"], "frontend_only")
        self.assertFalse(blocked["allowed"])
        for state in ("needs_user_input", "provisional"):
            with self.subTest(state=state):
                decision = dict(self.blocked, decision_state=state, executable=False, generation_route="")
                self.assertFalse(generation_gate(decision)["allowed"])

    def test_demo_is_not_executable_until_acknowledged(self):
        demo = decide(self.analysis, allow_demo=True)
        self.assertEqual(demo["decision_state"], "provisional")
        self.assertEqual(demo["generation_route"], "")
        self.assertFalse(demo["executable"])
        self.assertFalse(generation_gate(demo)["allowed"])
        acknowledged = generation_gate(demo, acknowledge_demo=True)
        self.assertTrue(acknowledged["allowed"])
        self.assertEqual(acknowledged["route"], "static_reconstruction")
        self.assertTrue(acknowledged["demo"])

    def test_unknown_state_is_refused(self):
        self.assertFalse(generation_gate({"decision_state": "whenever"})["allowed"])

    def test_every_architecture_state_route_combination(self):
        routes = ("", "static_reconstruction", "full_stack_website")
        for architecture in ("frontend_only", "full_stack"):
            for state in ("decided", "provisional", "needs_user_input"):
                for route in routes:
                    expected_route = {
                        "frontend_only": "static_reconstruction",
                        "full_stack": "full_stack_website",
                    }[architecture]
                    legal = (state == "decided" and route == expected_route) or (
                        state != "decided" and route == ""
                    )
                    with self.subTest(architecture=architecture, state=state, route=route):
                        decision = copy.deepcopy(self.blocked)
                        decision["architecture"] = architecture
                        decision["decision_state"] = state
                        decision["generation_route"] = route
                        decision["executable"] = state == "decided"
                        decision["backend_scope"]["resources"] = (
                            ["order"] if architecture == "full_stack" else []
                        )
                        decision["backend_scope"]["write_operations"] = (
                            ["order.create"] if architecture == "full_stack" else []
                        )
                        codes = set(validate_decision(decision, None, None).summary())
                        self.assertEqual(
                            not (codes & GATING_CODES), legal, sorted(codes & GATING_CODES)
                        )


class PersianCommerceSemanticsTests(unittest.TestCase):
    """B1.1/D3: destination, selection, action and entry are separate facts."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def _capabilities(self, plan):
        analysis = analyze(plan)
        return analysis, {
            item["id"]: item for item in analysis["capabilities"]
        }

    def test_cart_destination_navigation_is_not_add_to_cart(self):
        for label in ("سبد خرید", "مشاهده سبد خرید", "View cart", "Shopping cart"):
            with self.subTest(label=label):
                analysis, found = self._capabilities(add_nav(self.plan, label))
                self.assertNotIn("cap.add_to_cart", found)
                self.assertIn("cap.cart_navigation", found)
                self.assertEqual(found["cap.cart_navigation"]["classification"], OBSERVED)
                self.assertFalse(analysis["intent"]["cart_affordance"])

    def test_add_to_cart_actions_are_observed_and_are_not_destinations(self):
        for label in ("افزودن به سبد خرید", "اضافه کردن به سبد", "Add to cart"):
            with self.subTest(label=label):
                _analysis, found = self._capabilities(add_button(self.plan, label))
                self.assertIn("cap.add_to_cart", found)
                self.assertEqual(found["cap.add_to_cart"]["classification"], OBSERVED)
                self.assertNotIn("cap.cart_navigation", found)

    def test_product_selection_is_its_own_capability(self):
        _analysis, found = self._capabilities(add_button(self.plan, "انتخاب محصول"))
        self.assertIn("cap.product_selection", found)
        self.assertNotIn("cap.add_to_cart", found)
        self.assertNotIn("cap.cart_navigation", found)

    def test_no_cart_label_satisfies_two_cart_capabilities(self):
        labels = (
            "سبد خرید",
            "مشاهده سبد خرید",
            "افزودن به سبد خرید",
            "اضافه کردن به سبد",
            "انتخاب محصول",
            "بریم برای خرید",
            "Add to cart",
            "View cart",
            "Shopping cart",
        )
        for label in labels:
            for kind, build in (("nav", add_nav), ("button", add_button)):
                with self.subTest(label=label, kind=kind):
                    _analysis, found = self._capabilities(build(self.plan, label))
                    cart_facts = {
                        capability
                        for capability in ("cap.add_to_cart", "cap.cart_navigation")
                        if capability in found
                    }
                    self.assertLessEqual(len(cart_facts), 1, f"{label!r} satisfied {cart_facts}")

    def test_dukadoll_cta_stays_a_commerce_entry(self):
        _analysis, found = self._capabilities(self.plan)
        self.assertIn("cap.commerce_entry", found)
        self.assertEqual(found["cap.commerce_entry"]["classification"], OBSERVED)
        self.assertNotIn("cap.add_to_cart", found)
        self.assertNotIn("cap.cart_navigation", found)

    def test_bare_buy_word_is_not_a_commerce_entry(self):
        self.assertIsNone(signal_catalogue.pattern_of("S_COMMERCE_CTA").search("خرید بلیت"))
        blog = fx.load("blog")
        if blog is None:
            self.skipTest("the blog plan fixture is not present")
        analysis = analyze(add_nav(blog, "خرید بلیت", route="/tickets"))
        self.assertFalse(analysis["intent"]["commerce"])
        self.assertNotIn("cap.commerce_entry", {item["id"] for item in analysis["capabilities"]})


class AssumptionSecurityTests(unittest.TestCase):
    """B1.1/D2: an approval grants what it says, on one site, and nothing else."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def test_a_cart_statement_cannot_grant_payment(self):
        ledger = assumptions.load([fx.cart_assumption(permitted_capabilities=[
            "cap.persistent_cart",
            "cap.order_creation",
            "cap.payment_processing",
        ])])
        self.assertEqual(ledger.assumptions, [])
        self.assertTrue(any("payment" in item for item in ledger.rejected), ledger.rejected)
        decision = decide(analyze(self.plan, ledger=ledger))
        self.assertEqual(decision["decision_state"], "needs_user_input")

    def test_a_cart_statement_cannot_grant_accounts_or_shipping(self):
        for capability in ("cap.account_persistence", "cap.shipping_integration"):
            with self.subTest(capability=capability):
                ledger = assumptions.load(
                    [fx.cart_assumption(permitted_capabilities=["cap.persistent_cart", capability])]
                )
                self.assertEqual(ledger.assumptions, [], capability)

    def test_a_resource_no_capability_owns_is_refused(self):
        ledger = assumptions.load(
            [fx.cart_assumption(permitted_resources=["order", "order_line", "audit_log"])]
        )
        self.assertEqual(ledger.assumptions, [])
        self.assertTrue(any("audit_log" in item for item in ledger.rejected))

    def test_a_payment_resource_is_refused_under_a_cart_approval(self):
        ledger = assumptions.load(
            [fx.cart_assumption(permitted_resources=["order", "order_line", "payment", "account"])]
        )
        self.assertEqual(ledger.assumptions, [])
        self.assertTrue(any("payment" in item for item in ledger.rejected))

    def test_resources_come_from_capabilities_even_when_none_are_listed(self):
        ledger = assumptions.load([fx.cart_assumption(permitted_resources=[])])
        self.assertEqual(len(ledger.assumptions), 1)
        decision = decide(analyze(self.plan, ledger=ledger))
        self.assertEqual(decision["backend_scope"]["resources"], ["order", "order_line"])
        self.assertEqual(decision["backend_scope"]["write_operations"], ["order.create", "order_line.create"])

    def test_an_approval_from_another_site_is_refused(self):
        ledger = assumptions.load([fx.cart_assumption(site="https://example.org")])
        analysis = analyze(self.plan, ledger=ledger)
        decision = decide(analysis)
        self.assertEqual(decision["decision_state"], "needs_user_input")
        self.assertEqual(analysis["assumptions"]["approved"], [])
        self.assertTrue(any("not this reference" in item for item in analysis["assumptions"]["rejected"]))

    def test_an_approval_without_a_site_is_refused(self):
        ledger = assumptions.load([fx.cart_assumption(site="")])
        self.assertEqual(ledger.assumptions, [])
        self.assertTrue(any("site" in item for item in ledger.rejected))

    def test_a_vague_scope_cannot_grant_a_backend(self):
        ledger = assumptions.load(
            [fx.cart_assumption(scope="one generated reference product")]
        )
        self.assertEqual(len(ledger.assumptions), 1)  # the statement still mentions a cart
        payment = assumptions.load(
            [
                fx.assumption(
                    "ASM-VAGUE",
                    "the generated product must be complete and usable",
                    ["cap.payment_processing"],
                    ["payment"],
                    scope="one generated reference product",
                )
            ]
        )
        self.assertEqual(payment.assumptions, [])
        self.assertTrue(any("do not mention" in item for item in payment.rejected))

    def test_a_hand_built_unapproved_assumption_authorises_nothing(self):
        bad = Assumption(
            "ASM-X",
            "a generated shop must keep a cart",
            "shop",
            "owner",
            "2026-11-01T00:00:00Z",
            ("cap.persistent_cart", "cap.order_creation"),
            (),
            explicit_approval=False,
            site="https://dukadoll.com",
        )
        analysis = analyze(self.plan, ledger=AssumptionLedger(assumptions=[bad]))
        decision = decide(analysis)
        self.assertEqual(analysis["assumptions"]["approved"], [])
        self.assertTrue(analysis["assumptions"]["rejected"])
        self.assertEqual(decision["decision_state"], "needs_user_input")
        self.assertEqual(decision["generation_route"], "")

    def test_a_tampered_approval_status_does_not_authorise_generation(self):
        analysis = copy.deepcopy(analyze(self.plan))
        cart = capability(analysis, "cap.persistent_cart")
        cart["assumption_status"] = "approved"
        cart["assumption_id"] = "ASM-FAKE"
        decision = decide(analysis)
        self.assertEqual(decision["decision_state"], "needs_user_input")
        self.assertFalse(decision["executable"])

    def test_cart_approval_excludes_payment_and_shipping_explicitly(self):
        analysis = analyze(self.plan, ledger=assumptions.load([fx.cart_assumption()]))
        decision = decide(analysis)
        self.assertEqual(
            decision["excluded_capabilities"],
            ["cap.payment_processing", "cap.shipping_integration"],
        )
        self.assertNotIn("cap.account_persistence", decision["required_capabilities"])
        self.assertNotIn("account", decision["backend_scope"]["resources"])
        self.assertIn("payment", " ".join(decision["backend_scope"]["explicitly_excluded"]))

    def test_an_independent_payment_approval_joins_the_scope(self):
        ledger = assumptions.load([fx.cart_assumption(), fx.payment_assumption()])
        analysis = analyze(self.plan, ledger=ledger)
        decision = decide(analysis)
        self.assertEqual(
            decision["required_capabilities"],
            ["cap.order_creation", "cap.payment_processing", "cap.persistent_cart"],
        )
        self.assertEqual(decision["backend_scope"]["resources"], ["order", "order_line", "payment"])
        self.assertEqual(decision["excluded_capabilities"], ["cap.shipping_integration"])
        self.assertTrue(validate_semantics(analysis, self.plan).ok)
        self.assertTrue(validate_decision(decision, analysis, self.plan).ok)

    def test_validator_flags_a_foreign_site_entry(self):
        analysis = analyze(self.plan, ledger=assumptions.load([fx.cart_assumption()]))
        analysis["assumptions"]["approved"][0]["site"] = "https://example.org"
        report = validate_semantics(analysis, self.plan)
        self.assertIn("assumption.foreign_site", report.summary())

    def test_validator_flags_an_unauthorised_resource(self):
        analysis = analyze(self.plan, ledger=assumptions.load([fx.cart_assumption()]))
        decision = copy.deepcopy(decide(analysis))
        decision["backend_scope"]["resources"] = ["order", "order_line", "audit_log"]
        report = validate_decision(decision, analysis, self.plan)
        self.assertIn("scope.resource_unauthorised", report.summary())

    def test_validator_flags_a_write_to_an_unbounded_resource(self):
        analysis = analyze(self.plan, ledger=assumptions.load([fx.cart_assumption()]))
        decision = copy.deepcopy(decide(analysis))
        decision["backend_scope"]["write_operations"] = ["order.create", "audit_log.create"]
        report = validate_decision(decision, analysis, self.plan)
        self.assertIn("scope.write_operation", report.summary())

    def test_validator_flags_an_approved_capability_outside_the_scope(self):
        analysis = analyze(
            self.plan, ledger=assumptions.load([fx.cart_assumption(), fx.payment_assumption()])
        )
        decision = copy.deepcopy(decide(analysis))
        decision["required_capabilities"] = ["cap.order_creation", "cap.persistent_cart"]
        decision["backend_scope"]["resources"] = ["order", "order_line"]
        report = validate_decision(decision, analysis, self.plan)
        self.assertIn("scope.approved_outside_scope", report.summary())

    def test_validator_flags_an_excluded_yet_approved_capability(self):
        analysis = analyze(
            self.plan, ledger=assumptions.load([fx.cart_assumption(), fx.payment_assumption()])
        )
        decision = copy.deepcopy(decide(analysis))
        decision["excluded_capabilities"] = ["cap.payment_processing"]
        report = validate_decision(decision, analysis, self.plan)
        self.assertIn("scope.excluded_but_approved", report.summary())

    def test_expiry_is_documented_as_unsupported(self):
        self.assertNotIn("expires_at", Assumption.__dataclass_fields__)
        self.assertIn("Expiry is **not** supported", assumptions.__doc__)
        # No implicit window: an old but explicit approval is still honoured.
        ledger = assumptions.load([fx.cart_assumption(approved_at="1999-01-01T00:00:00Z")])
        self.assertEqual(len(ledger.assumptions), 1)


class EvidenceAffinityTests(unittest.TestCase):
    """B1.1/audit: an observed finding cites its own page, not merely a declared one."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def test_observed_evidence_on_a_foreign_page_is_rejected(self):
        analysis = copy.deepcopy(analyze(self.plan))
        observed = next(
            item for item in analysis["capabilities"] if item["classification"] == OBSERVED
        )
        own_pages = set(observed["page_ids"])
        foreign = next(page["id"] for page in self.plan["pages"] if page["id"] not in own_pages)
        reference = observed["evidence"][0]
        analysis["evidence_index"][reference] = {
            "kind": "page",
            "ref": next(page["url"] for page in self.plan["pages"] if page["id"] == foreign),
            "page": next(page["url"] for page in self.plan["pages"] if page["id"] == foreign),
            "page_id": foreign,
        }
        report = validate_semantics(analysis, self.plan)
        self.assertIn("evidence.foreign_page", report.summary())


class CorrelatedSignalTests(unittest.TestCase):
    """B1.1/audit: two route-derived groups are one observation."""

    @classmethod
    def setUpClass(cls):
        cls.plan = fx.load("dukadoll")

    def setUp(self):
        if self.plan is None:
            self.skipTest("the dukadoll plan fixture is not present")

    def test_route_only_capability_is_not_strongly_inferred(self):
        analysis = analyze(self.plan)
        routes = capability(analysis, "cap.catalog_routes")
        self.assertIsNotNone(routes)
        self.assertNotEqual(routes["classification"], STRONGLY_INFERRED)
        self.assertGreaterEqual(len(routes["signal_groups"]), 2)
        self.assertEqual(len(classify_independent(routes["signal_groups"])), 1)

    def test_the_product_entity_survives_on_an_independent_listing(self):
        analysis = analyze(self.plan)
        product = entity(analysis, "product")
        self.assertEqual(product["classification"], STRONGLY_INFERRED)
        self.assertIn("listing_shape", classify_independent(product["signal_groups"]))

    def test_a_route_family_alone_is_a_weak_candidate(self):
        pages = [
            fx.make_page("page-a", "/products/a", "https://weak.test/products/a", title="A"),
            fx.make_page("page-b", "/products/b", "https://weak.test/products/b", title="B"),
            fx.make_page("page-home", "/", "https://weak.test/", title="Home"),
        ]
        plan = fx.plan(pages, url="https://weak.test/", plan_id="wplan-weak")
        analysis = analyze(plan)
        self.assertTrue(validate_semantics(analysis, plan).ok)
        for item in analysis["entities"]:
            self.assertEqual(item["classification"], UNKNOWN_UNSUPPORTED)
            self.assertTrue(item["weak_candidate"])


def classify_independent(groups):
    """The classifier's independence collapse, for assertions."""
    from site_semantics.classify import independent_groups

    return independent_groups(groups)


class FixtureAvailabilityTests(unittest.TestCase):
    def test_missing_fixture_returns_none(self):
        self.assertIsNone(fx.load("no-such-fixture"))

    def test_synthetic_fixtures_are_labelled(self):
        self.assertIn("SYNTHETIC", fx.booking_plan()["_fixture_note"])
        self.assertIn("DERIVED", fx.contradicted_plan()["_fixture_note"])

    def test_empty_plan_is_refused(self):
        with self.assertRaises(AnalysisError):
            analyze({"pages": []})

    def test_entity_fields_reject_unsupported_types_directly(self):
        problems = entity_module.field_problems(
            {"fields": [{"name": "price", "type": "money"}]}
        )
        self.assertTrue(problems)
        self.assertIn("type", problems[0][0])


if __name__ == "__main__":
    unittest.main()
