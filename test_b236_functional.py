"""B2.3.6 functional acceptance: the fixture inspected live, then regenerated.

B2.3.5 exercised the functional path with a recorded plan because the inspector
refuses loopback addresses. This suite closes that gap without weakening SSRF
protection: the fixture is crawled over real HTTP by the normal inspector through
the test-only ``AddressPolicy`` switch in :mod:`b236_fixture_inspection`, and the
resulting fresh ``inspection.json`` is the input to the normal URL intake.

Everything the B2.3.5 suite asserted afterwards (approval binding, seal, generated
API surface, Django checks, migrations, generated tests, frontend build, and the
full HTTP security flow) still applies, so this class subclasses it and replaces
only the input stage.
"""

import json
import tempfile
import unittest
from pathlib import Path

import b236_live
import b235_fixtures as F
from b235_fixture_site import ControlledPostSite
from b236_fixture_inspection import fixture_policy, inspect_fixture
from fullstack import contract as C
from fullstack.from_url import url_to_application
from site_inspection.urls import UrlGuard
import test_b235_acceptance as B235


class FreshInspectionFunctionalTests(B235.FunctionalApplicationTests):
    """Scenario 3, but the contract is drafted from a live crawl of the fixture."""

    @classmethod
    def setUpClass(cls):
        # A killed runserver on Windows can hold its SQLite file for a moment.
        cls.temporary = tempfile.TemporaryDirectory(prefix="b236-functional-", ignore_cleanup_errors=True)
        cls.root = Path(cls.temporary.name)
        cls.site = ControlledPostSite(cls.root / "fixture").migrate().start()
        cls.audit = cls.root / "audit"
        cls.inspection_path, cls.inspection_result = inspect_fixture(cls.site, cls.audit)
        cls.project = cls.root / "Live Signal Desk"
        cls.blocked_target = cls.root / "blocked-project"
        cls.observations, cls.notes = cls._exercise()
        cls.plan_path = cls.inspection_path
        cls.project_result = url_to_application(
            url=str(cls.inspection_path),
            audit_dir=cls.audit,
            target=cls.blocked_target,
            facts=F.facts(),
            observations=cls.observations,
        )
        cls.approved_result = None
        if cls.project_result.code == "blocked.missing_approved_schema":
            contract = C.read_contract(cls.audit)
            from fullstack import operations as O

            evidence = O.read_evidence(cls.audit)
            approvals = F.approvals_for(contract, evidence)
            for entry in approvals:
                entry["site"] = contract["identity"]["origin"]
                entry["statement"] = "Approved exactly as described (B2.3.6 live-inspection test owner)."
            cls.approved_result = url_to_application(
                url=str(cls.inspection_path),
                audit_dir=cls.audit,
                target=cls.project,
                facts=F.facts(),
                observations=cls.observations,
                owner_approvals=approvals,
            )
        b236_live.write_journal(cls.audit, url=cls.site.base_url)
        cls.backend = cls.project / "backend"
        cls.db = cls.root / "application.sqlite3"
        cls.env = B235._env(cls.project, cls.db)

    # ------------------------------------------------------- fresh inspection
    def test_the_fixture_was_inspected_live(self):
        inspection = json.loads(self.inspection_path.read_text(encoding="utf-8"))
        self.assertEqual(inspection["inspection_version"], "1.0")
        self.assertGreaterEqual(len(inspection["pages"]), 3)
        self.assertEqual([page["url"] for page in inspection["pages"] if page["status"] != 200], [])
        self.assertEqual(inspection["origin"], self.site.base_url)
        self.assertIn(self.site.base_url, json.dumps(inspection))

    def test_the_decision_came_from_fresh_evidence(self):
        decision = json.loads((self.audit / "decision.json").read_text(encoding="utf-8"))
        self.assertEqual(decision["architecture"], "full_stack")
        self.assertEqual(decision["decision_state"], "decided")
        self.assertEqual(decision["rule_id"], "R2_OBSERVED_WRITES")
        contract = C.read_contract(self.audit)
        self.assertEqual(contract["identity"]["origin"], self.site.base_url)
        self.assertNotEqual(contract["identity"]["origin"], "https://example.test")

    def test_every_stage_from_fetch_to_approval_requests_ran(self):
        journal = json.loads((self.audit / "live_stages.json").read_text(encoding="utf-8"))
        stages = {stage["stage"]: stage for stage in journal["stages"]}
        for name in (
            "2_live_fetch",
            "3_page_inspection",
            "4_evidence",
            "5_analysis",
            "6_architecture",
            "7_contract_draft",
            "8_validation",
            "9_approval_requests",
        ):
            self.assertTrue(stages[name].get("executed"), name)
        self.assertEqual(journal["architecture"]["value"], "full_stack")
        self.assertEqual(journal["contract"]["resources"], ["post"])
        self.assertTrue(journal["approval_requests_written"])

    def test_generated_pages_wrap_at_phone_width(self):
        # A browser run at 390px found the record rows 104px too wide; the
        # generator must emit a wrap so the reviewed layout stays inside the
        # viewport. This asserts the generated source, and the browser report
        # (b236_audit/browser) asserts the rendered result.
        css = (self.project / "frontend" / "src" / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".rows li", css)
        rows_rule = next(line for line in css.splitlines() if line.startswith(".rows li"))
        self.assertIn("flex-wrap: wrap", rows_rule)

    def test_generated_dev_flow_trusts_the_vite_origin(self):
        # The browser login was refused with 403 until the dev proxy origin was
        # trusted; DEBUG=1 is the documented development flow.
        settings = (self.backend / "config" / "settings.py").read_text(encoding="utf-8")
        self.assertIn("127.0.0.1:5173", settings)
        example = (self.project / ".env.example").read_text(encoding="utf-8")
        self.assertIn("127.0.0.1:5173", example)

    def test_loopback_was_only_reachable_through_the_test_policy(self):
        self.assertTrue(fixture_policy().allow_loopback)
        verdict = UrlGuard().check(self.site.base_url)
        self.assertFalse(verdict.allowed, "production policy allowed the fixture")


if __name__ == "__main__":
    unittest.main(verbosity=2)
