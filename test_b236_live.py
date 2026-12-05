"""B2.3.6 live URL acceptance: fresh public sites through the normal URL entry.

These tests are gated behind ``B236_LIVE=1`` because they contact the public
internet. Run them with:

    B236_LIVE=1 python -m unittest test_b236_live

Each class performs exactly one live inspection and then asserts several facts
about it, so the crawl is paid once. The assertions are about what the run
*recorded*, never about what a module is expected to do: page counts come from
``inspection.json``, the decision comes from ``decision.json`` and the refusal
comes from the intake result.

Nothing here supplies a recorded plan, a hand-built specification or a contract.
The ``AddressPolicy`` tests at the end prove the loopback opt-in stays out of the
production path.
"""

import json
import os
import unittest
from pathlib import Path

import b236_live
from fullstack import contract as C
from fullstack import intake
from fullstack.from_url import url_to_application
from site_inspection.limits import InspectionLimits
from site_inspection.urls import AddressPolicy, UrlGuard

LIVE = os.environ.get("B236_LIVE") == "1"
ROOT = Path(__file__).resolve().parent
AUDIT_ROOT = ROOT / "b236_audit"
PYTHON_ORG = "https://www.python.org/"
BOOKS = "https://books.toscrape.com/"


def _rerun_or_load(audit_name, url):
    """Run the live intake now; reuse the recorded run only if it just happened.

    A dedicated run keeps the test self-contained. ``B236_REUSE=1`` exists for the
    report's repeated assertions, and it is opt-in so a normal run always crawls.
    """
    audit = AUDIT_ROOT / audit_name
    journal_path = audit / "live_stages.json"
    if os.environ.get("B236_REUSE") == "1" and journal_path.is_file():
        result_path = audit / "live_result.json"
        if result_path.is_file():
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            return audit, payload, json.loads(journal_path.read_text(encoding="utf-8"))
    result = url_to_application(url=url, audit_dir=audit)
    payload = {
        "status": result.status,
        "code": result.code,
        "message": result.message,
        "details": result.details or {},
    }
    (audit / "live_result.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    _journal_path, report = b236_live.write_journal(audit, url=url)
    return audit, payload, report


@unittest.skipUnless(LIVE, "set B236_LIVE=1 to inspect the public internet")
class PythonOrgLiveTests(unittest.TestCase):
    """Scenario A: a fresh static/content site through the URL entry point."""

    @classmethod
    def setUpClass(cls):
        cls.audit, cls.result, cls.journal = _rerun_or_load("python_url", PYTHON_ORG)
        cls.inspection = json.loads((cls.audit / "inspection" / "inspection.json").read_text(encoding="utf-8"))
        cls.decision = json.loads((cls.audit / "decision.json").read_text(encoding="utf-8"))
        cls.semantics = json.loads((cls.audit / "semantics.json").read_text(encoding="utf-8"))

    def test_the_site_was_fetched_and_pages_inspected(self):
        pages = self.inspection["pages"]
        self.assertGreaterEqual(len(pages), 5, "the live crawl covered too few pages")
        self.assertEqual([page["url"] for page in pages if page["status"] != 200], [])
        self.assertEqual(self.journal["coverage"]["pages_failed"], 0)
        for page in pages:
            self.assertGreater(page.get("body_bytes") or 0, 0, page["url"])
            self.assertGreater(len((page.get("structure") or {}).get("heading_outline") or []), 0, page["url"])
        self.assertEqual(self.inspection["entry_url"] if "entry_url" in self.inspection else PYTHON_ORG, PYTHON_ORG)

    def test_every_stage_left_an_artifact(self):
        by_name = {stage["stage"]: stage for stage in self.journal["stages"]}
        for stage in ("2_live_fetch", "3_page_inspection", "4_evidence", "5_analysis", "6_architecture"):
            self.assertTrue(by_name[stage].get("executed"), stage)
            self.assertTrue(by_name[stage]["artifacts"], stage)
        self.assertFalse(by_name["7_contract_draft"].get("executed"), "a static site drafted a contract")
        self.assertFalse(self.journal["contract"]["written"])
        self.assertFalse(self.journal["approval_requests_written"])

    def test_the_architecture_is_frontend_only_and_decided(self):
        self.assertEqual(self.decision["architecture"], "frontend_only")
        self.assertEqual(self.decision["decision_state"], "decided")
        self.assertEqual(self.decision["rule_id"], "R7_READ_ONLY_PRODUCT")
        self.assertEqual(self.decision["generation_route"], "static_reconstruction")
        self.assertTrue(self.decision["executable"])

    def test_evidence_is_extracted_and_cited(self):
        evidence = self.semantics.get("evidence_index") or {}
        self.assertGreaterEqual(len(evidence), 4)
        cited = set(self.decision["evidence"])
        self.assertTrue(cited)
        self.assertTrue(cited <= set(evidence), "the decision cites evidence the analysis did not record")
        self.assertGreaterEqual(self.journal["coverage"]["evidence_items"], 4)
        for identifier in cited:
            self.assertTrue(evidence[identifier].get("page"), identifier)

    def test_the_intake_refuses_to_draft_and_writes_no_contract(self):
        self.assertFalse(self.result["status"] == "ok")
        self.assertEqual(self.result["code"], "refused.route_architecture_mismatch")
        self.assertIsNone(C.read_contract(self.audit))
        self.assertFalse((self.audit / "app_contract.json").exists())
        self.assertFalse((self.audit / "app_contract.sealed.json").exists())


@unittest.skipUnless(LIVE, "set B236_LIVE=1 to inspect the public internet")
class BooksLiveTests(unittest.TestCase):
    """Scenario B: a fresh catalogue site, classified without invented commerce."""

    @classmethod
    def setUpClass(cls):
        cls.audit, cls.result, cls.journal = _rerun_or_load("books_url", BOOKS)
        cls.inspection = json.loads((cls.audit / "inspection" / "inspection.json").read_text(encoding="utf-8"))
        cls.decision = json.loads((cls.audit / "decision.json").read_text(encoding="utf-8"))
        cls.semantics = json.loads((cls.audit / "semantics.json").read_text(encoding="utf-8"))

    def test_the_site_was_fetched_and_pages_inspected(self):
        pages = self.inspection["pages"]
        self.assertGreaterEqual(len(pages), 5)
        self.assertEqual([page["url"] for page in pages if page["status"] != 200], [])
        catalogue_routes = [page["url"] for page in pages if "/catalogue/" in page["url"]]
        self.assertTrue(catalogue_routes, "the crawl never reached a catalogue route")

    def test_the_catalogue_is_observed_with_provenance(self):
        capabilities = {item["id"]: item for item in self.semantics.get("capabilities") or []}
        self.assertIn("cap.catalog_routes", capabilities)
        self.assertIn("cap.browse_listing", capabilities)
        self.assertIn("cap.add_to_cart", capabilities)
        for identifier in ("cap.catalog_routes", "cap.browse_listing", "cap.add_to_cart"):
            self.assertTrue(capabilities[identifier].get("evidence"), identifier)
        # The catalogue family is inferred, not asserted: its basis and the routes it
        # was inferred from are both recorded.
        entity = self.semantics["entities"][0]
        self.assertEqual(entity["name"], "catalogue")
        self.assertEqual(entity["basis"], "inferred")
        self.assertEqual(entity["classification"], "STRONGLY_INFERRED")
        self.assertGreaterEqual(len(entity["routes"]), 5)
        self.assertFalse(entity["write_affordance"]["observed"], "a listing was mistaken for an authoring form")

    def test_transactional_behaviour_is_blocked_not_invented(self):
        self.assertEqual(self.decision["architecture"], "frontend_only")
        self.assertEqual(self.decision["decision_state"], "needs_user_input")
        self.assertEqual(self.decision["rule_id"], "R1_COMMERCE_TRANSACTION")
        self.assertFalse(self.decision["executable"])
        unresolved = set(self.decision["unresolved_requirements"])
        self.assertIn("cap.order_creation", unresolved)
        self.assertIn("cap.persistent_cart", unresolved)
        self.assertEqual(self.decision["backend_scope"]["write_operations"], [])

    def test_the_intake_returns_the_safe_blocked_result(self):
        self.assertEqual(self.result["status"], "blocked")
        self.assertEqual(self.result["code"], "blocked.needs_user_input")
        capabilities = self.result["details"]["capabilities"]
        self.assertIn("cap.catalog_routes", capabilities)
        self.assertIn("cap.add_to_cart", capabilities)
        self.assertIsNone(C.read_contract(self.audit))
        self.assertFalse(self.journal["approval_requests_written"])
        unknowns = self.result["details"].get("unknowns") or []
        named = {item.get("capability") for item in unknowns}
        for unsupported in ("cap.payment_processing", "cap.shipping_integration"):
            self.assertIn(unsupported, named)


class LoopbackPolicyStaysTestOnlyTests(unittest.TestCase):
    """The fixture's live inspection must not weaken production SSRF protection."""

    def test_the_default_policy_refuses_loopback(self):
        verdict = UrlGuard(AddressPolicy()).check("http://127.0.0.1:8000/")
        self.assertFalse(verdict.allowed)
        # Either denial is a refusal: a non-default port is rejected before the
        # address is even resolved, and the default port is rejected on the address.
        self.assertIn(verdict.reason, ("port", "address"))
        on_default_port = UrlGuard(AddressPolicy()).check("http://127.0.0.1/")
        self.assertFalse(on_default_port.allowed)
        self.assertEqual(on_default_port.reason, "address")

    def test_the_default_limits_carry_the_strict_policy(self):
        self.assertFalse(InspectionLimits().address_policy.allow_loopback)
        self.assertFalse(InspectionLimits().address_policy.allow_private)

    def test_the_intake_offers_no_loopback_switch(self):
        import inspect as python_inspect

        signature = python_inspect.signature(intake.draft)
        self.assertNotIn("allow_loopback", signature.parameters)
        signature = python_inspect.signature(intake.inspect)
        self.assertNotIn("allow_loopback", signature.parameters)


if __name__ == "__main__":
    unittest.main(verbosity=2)
