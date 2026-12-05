"""Acceptance tests for the Phase B2.2 static reconstruction pipeline.

Every test that asserts "blocked" also asserts that no project was published and
that staging is gone: the status alone would not prove the output invariant.

The `slow` tests need Node (``npm install``/``npm run build``) and Chromium
(browser verification). They are skipped unless ``SITE_PIPELINE_SLOW=1``:

    SITE_PIPELINE_SLOW=1 venv/Scripts/python.exe -m unittest test_site_pipeline
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core.orchestrator import Orchestrator
from core.website_request import parse_website_request
from site_pipeline import ReconstructionConfig, ReconstructionResult, reconstruct_website
from site_pipeline import approval as approval_module
from site_pipeline import artifacts
from site_pipeline import safety
from site_pipeline.cli import parse_argv
from site_pipeline.gate import authorize, unowned_scope_resources
from site_pipeline.result import CODES
from site_semantics import analyze, decide, validate_decision
from site_semantics import assumptions as assumption_module
from website_inspired.brief import build_brief
from website_inspired.frontend import route_map
from website_plan import validate_plan

ROOT = Path(__file__).resolve().parent
SLOW = os.environ.get("SITE_PIPELINE_SLOW") == "1"

FIXTURES = {
    "python": ROOT / "f22_audit" / "python.org" / "plan" / "website_plan.json",
    "blog": ROOT / "f23_audit" / "blog.python.org" / "website_plan.json",
    "books": ROOT / "f23_audit" / "books.toscrape.com" / "plan" / "website_plan.json",
    "dukadoll": ROOT / "f23_audit" / "dukadoll.com" / "website_plan.json",
    "mozilla": ROOT / "f22_audit" / "mozilla.org" / "plan" / "website_plan.json",
}


def load_fixture(name):
    path = FIXTURES[name]
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def validate_for_gate(decision, analysis, plan):
    """Whether a decision is internally valid (the gate's first check)."""
    return validate_decision(decision, analysis, plan).ok


def make_link_to_dir(target, link):
    """A real directory link: a symlink where allowed, a Windows junction otherwise.

    Creating a *file* symlink needs SeCreateSymbolicLinkPrivilege on Windows, which
    an ordinary process does not hold; a junction is a real reparse point that can
    be created without it, so the escape behaviour is still exercised for real.
    """
    target, link = Path(target), Path(link)
    target.mkdir(parents=True, exist_ok=True)
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(str(target), str(link), target_is_directory=True)
        return link
    except (OSError, NotImplementedError, AttributeError):
        pass
    if os.name == "nt":
        created = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            text=True,
        )
        if created.returncode == 0:
            return link
    raise unittest.SkipTest("this platform does not allow an unprivileged directory link")


def make_dangling_link(link):
    """A link whose destination does not exist, created without extra privileges."""
    link = Path(link)
    try:
        os.symlink(str(link) + ".gone", str(link))
        return link
    except (OSError, NotImplementedError, AttributeError):
        pass
    if os.name == "nt":
        holder = link.parent / (link.name + ".holder")
        make_link_to_dir(holder, link)
        shutil.rmtree(holder)
        return link
    raise unittest.SkipTest("this platform does not allow an unprivileged dangling link")


APPROVAL_STATEMENT = "The owner approved a persistent cart and order creation for this shop."


class PipelineCase(unittest.TestCase):
    """A scratch audit directory and output root per run."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="b22-pipeline-"))
        self.addCleanup(shutil.rmtree, self.base, True)

    def run_fixture(self, name, **overrides):
        plan = load_fixture(name)
        if plan is None:
            self.skipTest(f"the {name} fixture is not present")
        request = parse_website_request(plan["source"]["url"])
        options = dict(
            output_dir=self.base / "audit" / name,
            plan_path=FIXTURES[name],
            output_root=str(self.base / "output"),
            build=False,
            verify=False,
        )
        options.update(overrides)
        result = reconstruct_website(
            request, config=ReconstructionConfig(**options), log=lambda message: None
        )
        return plan, result

    @property
    def output_root(self):
        return self.base / "output"

    def published(self):
        root = self.output_root
        if not root.exists():
            return []
        reserved = {".staging", safety.LOCK_DIRNAME}
        return sorted(
            entry.name for entry in root.iterdir() if entry.is_dir() and entry.name not in reserved
        )

    def staging_entries(self):
        staging = self.output_root / ".staging"
        if not staging.exists():
            return []
        return sorted(entry.name for entry in staging.iterdir())

    def assert_no_project_published(self):
        self.assertEqual(self.published(), [], "a non-ok run published a project")
        self.assertEqual(self.staging_entries(), [], "staging was not discarded")

    def write_approvals(self, *entries, name="approvals.json"):
        path = self.base / name
        path.write_text(json.dumps({"assumptions": list(entries)}), encoding="utf-8")
        return path

    def run_plan(self, plan, plan_path, slug="run", **overrides):
        """Run one plan from an explicit path (a variant plan, not a fixture)."""
        request = parse_website_request(plan["source"]["url"])
        options = dict(
            output_dir=self.base / "audit" / slug,
            plan_path=Path(plan_path),
            output_root=str(self.base / "output"),
            build=False,
            verify=False,
        )
        options.update(overrides)
        return reconstruct_website(
            request, config=ReconstructionConfig(**options), log=lambda message: None
        )


def approval_entry(plan, **overrides):
    """A valid, hash-bound approval for ``plan``'s site and a persistent cart."""
    source = plan.get("source") or {}
    entry = {
        "assumption_id": "approval-cart",
        "statement": APPROVAL_STATEMENT,
        "scope": "cart and order creation",
        "site": source.get("origin") or source.get("url") or "",
        "approved_by": "owner",
        "approved_at": "2026-11-01T12:00:00+00:00",
        "permitted_capabilities": ["cap.persistent_cart"],
        "permitted_resources": ["order"],
        "explicit_approval": True,
        "plan_sha256": approval_module.plan_sha256(plan),
    }
    entry.update(overrides)
    for key in [key for key, value in overrides.items() if value is None]:
        entry.pop(key, None)
    return entry


class StaticFixtureTests(PipelineCase):
    """A: python.org and blog.python.org generate and publish, offline."""

    def test_python_org_publishes(self):
        plan, result = self.run_fixture("python")
        self.assertEqual(result.status, "ok", result.message)
        self.assertEqual(result.exit_code, 0)
        target = Path(result.project_path)
        self.assertTrue(target.is_dir())
        self.assertEqual(self.staging_entries(), [], "staging survived a successful run")
        self.assertTrue((target / "frontend" / "index.html").is_file())
        self.assertTrue((target / "website_brief.json").is_file())
        self.assertFalse((target / "backend").exists(), "a static run wrote a backend")
        brief = json.loads((Path(result.audit_dir) / "website_brief.json").read_text(encoding="utf-8"))
        self.assertEqual(result.details["routes"], route_map(brief))
        self.assertGreaterEqual(len(result.details["routes"]), 1)
        self.assertTrue(all(route.startswith("/") for route in result.details["routes"]))
        audit = Path(result.audit_dir)
        for name in (
            "website_plan.json",
            "semantics.json",
            "decision.json",
            "gate.json",
            "website_brief.json",
            "result.json",
            "result.md",
        ):
            self.assertTrue((audit / name).is_file(), f"missing audit artifact {name}")

    def test_blog_python_org_publishes(self):
        plan, result = self.run_fixture("blog")
        self.assertEqual(result.status, "ok", result.message)
        self.assertEqual(self.published(), [Path(result.project_path).name])
        self.assertIn("gate.json", os.listdir(result.audit_dir))
        brief = json.loads((Path(result.audit_dir) / "website_brief.json").read_text(encoding="utf-8"))
        self.assertEqual(result.details["routes"], route_map(brief))
        self.assertGreaterEqual(len(result.details["routes"]), 1)
        self.assertTrue(all(route.startswith("/") for route in result.details["routes"]))

    def test_result_json_states_the_same_status(self):
        _, result = self.run_fixture("python")
        payload = json.loads((Path(result.audit_dir) / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["status"], result.status)
        self.assertEqual(payload["code"], result.code)
        self.assertEqual(payload["exit_code"], 0)
        self.assertEqual(payload["project_path"], result.project_path)


class BlockedFixtureTests(PipelineCase):
    """B: books.toscrape.com and dukadoll.com remain blocked, with no output."""

    def test_books_is_blocked(self):
        _, result = self.run_fixture("books")
        self.assertEqual(result.status, "blocked", result.message)
        self.assertEqual(result.code, "blocked.needs_user_input")
        self.assertEqual(result.exit_code, 2)
        self.assertEqual(result.project_path, "")
        self.assert_no_project_published()
        self.assertTrue((Path(result.audit_dir) / "result.json").is_file())

    def test_dukadoll_is_blocked(self):
        _, result = self.run_fixture("dukadoll")
        self.assertEqual(result.status, "blocked", result.message)
        self.assertEqual(result.code, "blocked.needs_user_input")
        self.assertIn("cap.persistent_cart", result.message)
        self.assert_no_project_published()


class FullStackRefusalTests(PipelineCase):
    """C: Mozilla must not generate a backend or claim full-stack success."""

    def test_mozilla_is_refused_as_full_stack(self):
        plan, result = self.run_fixture("mozilla")
        self.assertEqual(result.status, "refused", result.message)
        self.assertEqual(result.code, "refused.full_stack_not_enabled")
        self.assertEqual(result.exit_code, 3)
        self.assertEqual(result.project_path, "")
        self.assert_no_project_published()
        self.assertFalse((self.base / "output").exists(), "a refusal created the output root")
        self.assertNotIn("site_pipeline.fullstack", os.listdir(ROOT / "site_pipeline"))

    def test_mozilla_decision_is_full_stack(self):
        plan = load_fixture("mozilla")
        analysis = analyze(plan)
        decision = decide(analysis)
        self.assertEqual(decision["architecture"], "full_stack")
        self.assertEqual(unowned_scope_resources(decision, decision["required_capabilities"]), ["website"])
        gate = authorize(decision, analysis, plan)
        self.assertFalse(gate.allowed)
        self.assertEqual(gate.code, "refused.full_stack_not_enabled")

    def test_no_fullstack_module_exists(self):
        import importlib.util

        self.assertIsNone(importlib.util.find_spec("site_pipeline.fullstack"))


class GateMatrixTests(PipelineCase):
    """D: the gate is the only authorisation boundary."""

    def setUp(self):
        super().setUp()
        self.plan = load_fixture("python")
        if self.plan is None:
            self.skipTest("the python.org fixture is not present")
        self.analysis = analyze(self.plan)
        self.decision = decide(self.analysis)

    def test_decided_static_is_allowed(self):
        gate = authorize(self.decision, self.analysis, self.plan)
        self.assertTrue(gate.allowed)
        self.assertEqual(gate.route, "static_reconstruction")

    def test_forged_blocked_decision_is_refused(self):
        forged = json.loads(json.dumps(self.decision))
        forged["decision_state"] = "needs_user_input"
        forged["generation_route"] = "static_reconstruction"
        forged["executable"] = True
        gate = authorize(forged, self.analysis, self.plan)
        self.assertFalse(gate.allowed)
        self.assertEqual(gate.code, "refused.decision_invalid")

    def test_provisional_requires_acknowledgement(self):
        forged = json.loads(json.dumps(self.decision))
        forged["decision_state"] = "provisional"
        forged["executable"] = False
        forged["generation_route"] = ""
        forged["generation_conditions"] = ["the caller must acknowledge the demo"]
        gate = authorize(forged, self.analysis, self.plan)
        self.assertFalse(gate.allowed)
        self.assertEqual(gate.code, "blocked.provisional_unacknowledged")
        acknowledged = authorize(forged, self.analysis, self.plan, acknowledge_demo=True)
        self.assertTrue(acknowledged.allowed)
        self.assertEqual(acknowledged.route, "static_reconstruction")

    def test_full_stack_decision_never_reaches_a_generator(self):
        # A *valid* full-stack decision (not a forge) is still refused: the
        # B2.2 scope lock is independent of the semantic layer.
        plan = load_fixture("mozilla")
        if plan is None:
            self.skipTest("the mozilla fixture is not present")
        analysis = analyze(plan)
        decision = decide(analysis)
        self.assertTrue(validate_for_gate(decision, analysis, plan))
        gate = authorize(decision, analysis, plan)
        self.assertFalse(gate.allowed)
        self.assertEqual(gate.code, "refused.full_stack_not_enabled")

    def test_rejected_approval_blocks_generation(self):
        bound, identity = approval_module.bind(
            approval_module.read_approvals(self._approval_file()), self.plan
        )
        self.assertTrue(approval_module.rejected(bound), "the foreign approval was accepted")
        self.assertIn("not this reference", approval_module.rejected(bound)[0])
        gate = authorize(self.decision, self.analysis, self.plan, bound)
        self.assertFalse(gate.allowed)
        self.assertEqual(gate.code, "blocked.approval_rejected")

    def _approval_file(self):
        # The hash is correct for this plan, so the *only* reason to reject this
        # entry is that it names another site: host binding is still checked.
        payload = {
            "assumptions": [
                {
                    "assumption_id": "approval-foreign",
                    "statement": "The owner approved a persistent shopping cart for another site.",
                    "scope": "cart and order creation",
                    "site": "rec-not-this-one",
                    "approved_by": "owner",
                    "approved_at": "2026-11-01T12:00:00+00:00",
                    "permitted_capabilities": ["cap.persistent_cart"],
                    "permitted_resources": ["order"],
                    "explicit_approval": True,
                    "plan_sha256": approval_module.plan_sha256(self.plan),
                }
            ]
        }
        path = self.base / "approvals.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path


class OutputSafetyTests(PipelineCase):
    """E: nothing is overwritten, nothing partial is published."""

    def test_existing_project_is_never_overwritten(self):
        plan = load_fixture("python")
        if plan is None:
            self.skipTest("the python.org fixture is not present")
        from website_inspired.brief import build_brief
        from website_inspired.generate import _safe_project_name

        name = _safe_project_name(build_brief(plan))
        existing = self.output_root / name
        existing.mkdir(parents=True)
        sentinel = existing / "KEEP.txt"
        sentinel.write_text("original", encoding="utf-8")

        request = parse_website_request(plan["source"]["url"])
        result = reconstruct_website(
            request,
            config=ReconstructionConfig(
                output_dir=self.base / "audit",
                plan_path=FIXTURES["python"],
                output_root=str(self.output_root),
                build=False,
                verify=False,
            ),
            log=lambda message: None,
        )
        self.assertEqual(result.status, "refused", result.message)
        self.assertEqual(result.code, "refused.output_exists")
        self.assertEqual(result.exit_code, 3)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "original")
        self.assertEqual(sorted(entry.name for entry in existing.iterdir()), ["KEEP.txt"])
        self.assertEqual(self.staging_entries(), [])

    def test_failed_generation_discards_staging(self):
        plan = load_fixture("python")
        if plan is None:
            self.skipTest("the python.org fixture is not present")
        request = parse_website_request(plan["source"]["url"])
        config = ReconstructionConfig(
            output_dir=self.base / "audit",
            plan_path=FIXTURES["python"],
            output_root=str(self.output_root),
            build=False,
            verify=False,
        )
        with mock.patch("site_pipeline.pipeline.check_project", return_value=["broken output"]):
            result = reconstruct_website(request, config=config, log=lambda message: None)
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.code, "failed.generation")
        self.assertEqual(result.exit_code, 4)
        self.assertEqual(self.published(), [])
        self.assertEqual(self.staging_entries(), [])
        self.assertTrue(result.staging_discarded)

    def test_audit_artifacts_are_confined(self):
        audit = self.base / "audit"
        audit.mkdir(parents=True)
        with self.assertRaises(artifacts.ArtifactError):
            artifacts.write_json(audit, "../escaped.json", {"x": 1})
        self.assertFalse((self.base / "escaped.json").exists())

    def test_resume_without_a_plan_fails(self):
        request = parse_website_request("https://www.python.org")
        result = reconstruct_website(
            request,
            config=ReconstructionConfig(
                output_dir=self.base / "empty-audit",
                resume=True,
                output_root=str(self.output_root),
                build=False,
                verify=False,
            ),
            log=lambda message: None,
        )
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.code, "failed.resume_without_plan")
        self.assert_no_project_published()


class ResultContractTests(unittest.TestCase):
    def test_exit_codes(self):
        for status, code, exit_code in (
            ("ok", "ok.published", 0),
            ("blocked", "blocked.needs_user_input", 2),
            ("refused", "refused.full_stack_not_enabled", 3),
            ("failed", "failed.generation", 4),
        ):
            result = ReconstructionResult(status=status, code=code)
            self.assertEqual(result.exit_code, exit_code)
            self.assertEqual(result.to_dict()["exit_code"], exit_code)
            self.assertEqual(result.ok, status == "ok")

    def test_codes_are_closed_and_consistent(self):
        for code in CODES:
            status = code.split(".", 1)[0]
            ReconstructionResult(status=status, code=code)
        with self.assertRaises(ValueError):
            ReconstructionResult(status="ok", code="ok.invented")
        with self.assertRaises(ValueError):
            ReconstructionResult(status="ok", code="failed.generation")


class CliTests(unittest.TestCase):
    """D: flags route the request, never the prompt; exit codes are the contract."""

    def test_flags_are_stripped_from_the_prompt(self):
        command = parse_argv(["--demo", "https://www.python.org"])
        self.assertEqual(command.prompt, "https://www.python.org")
        self.assertTrue(command.options.demo)
        self.assertEqual(command.usage_error, "")

    def test_flags_anywhere(self):
        command = parse_argv(["build", "a", "shop", "--approvals", "a.json"])
        self.assertEqual(command.prompt, "build a shop")
        self.assertEqual(str(command.options.approvals), "a.json")

    def test_unknown_flag_is_a_usage_error(self):
        command = parse_argv(["--nope", "https://x.com"])
        self.assertIn("unknown option", command.usage_error)
        self.assertEqual(command.prompt, "https://x.com")

    def test_help(self):
        command = parse_argv(["--help"])
        self.assertTrue(command.help)
        self.assertEqual(command.prompt, "")

    def test_url_request_routes_to_the_pipeline(self):
        import main

        result = ReconstructionResult(status="refused", code="refused.full_stack_not_enabled")
        with mock.patch.object(main, "reconstruct_website", return_value=result) as pipeline:
            with mock.patch("sys.argv", ["main.py", "https://www.python.org", "--no-verify"]):
                with mock.patch("builtins.print"):
                    exit_code = main.main()
        self.assertEqual(exit_code, 3)
        pipeline.assert_called_once()
        request = pipeline.call_args.args[0]
        self.assertEqual(request.url, "https://www.python.org/")
        self.assertFalse(pipeline.call_args.kwargs["config"].verify)

    def test_legacy_prompt_keeps_the_generic_planner(self):
        import main

        with mock.patch.object(Orchestrator, "build_project", return_value=True) as planner:
            with mock.patch("sys.argv", ["main.py", "build", "a", "todo", "app"]):
                with mock.patch("builtins.print"):
                    exit_code = main.main()
        self.assertEqual(exit_code, 0)
        planner.assert_called_once_with("build a todo app")

    def test_usage_error_exits_one_without_running_anything(self):
        import main

        with mock.patch.object(Orchestrator, "build_project") as planner:
            with mock.patch("sys.argv", ["main.py", "--nope"]):
                with mock.patch("builtins.print"):
                    exit_code = main.main()
        self.assertEqual(exit_code, 1)
        planner.assert_not_called()


class OrchestratorDelegationTests(unittest.TestCase):
    """D/E: the URL path delegates; the bool projection never claims success."""

    def test_build_project_returns_false_for_every_non_ok_result(self):
        for status, code in (
            ("blocked", "blocked.needs_user_input"),
            ("refused", "refused.full_stack_not_enabled"),
            ("failed", "failed.generation"),
        ):
            result = ReconstructionResult(status=status, code=code)
            with mock.patch("site_pipeline.reconstruct_website", return_value=result):
                with mock.patch("builtins.print"):
                    self.assertFalse(Orchestrator().build_project("https://www.python.org"))

    def test_build_project_returns_true_for_ok(self):
        result = ReconstructionResult(status="ok", code="ok.published")
        with mock.patch("site_pipeline.reconstruct_website", return_value=result):
            with mock.patch("builtins.print"):
                self.assertTrue(Orchestrator().build_project("https://www.python.org"))

    def test_non_url_prompt_does_not_reach_the_pipeline(self):
        orchestrator = Orchestrator()
        with mock.patch("site_pipeline.reconstruct_website") as pipeline:
            with mock.patch.object(
                orchestrator.manager, "plan_project", side_effect=RuntimeError("planner outage")
            ):
                with mock.patch("builtins.print"):
                    self.assertFalse(orchestrator.build_project("build a todo app"))
        pipeline.assert_not_called()


class CanonicalHashTests(unittest.TestCase):
    def test_hash_is_stable_and_order_independent(self):
        plan = load_fixture("python")
        if plan is None:
            self.skipTest("the python.org fixture is not present")
        reordered = dict(reversed(list(plan.items())))
        self.assertEqual(approval_module.plan_sha256(plan), approval_module.plan_sha256(reordered))
        changed = json.loads(json.dumps(plan))
        changed["project"]["name"] = changed["project"]["name"] + " II"
        self.assertNotEqual(approval_module.plan_sha256(plan), approval_module.plan_sha256(changed))


@unittest.skipUnless(SLOW, "set SITE_PIPELINE_SLOW=1 to run the build and browser tier")
class RuntimeVerificationTests(PipelineCase):
    """F: a real build, a real browser, real routes and assets."""

    def test_python_org_builds_and_verifies(self):
        plan, result = self.run_fixture("python", build=True, verify=True)
        self.assertEqual(result.status, "ok", result.message)
        self.assertTrue(result.checks["build"]["ok"], result.checks.get("build"))
        self.assertTrue(result.checks["verification"]["ok"], result.checks.get("verification"))

        target = Path(result.project_path)
        self.assertTrue((target / "frontend" / "dist" / "index.html").is_file(), "no built bundle")

        payload = json.loads(
            (Path(result.audit_dir) / "verification.json").read_text(encoding="utf-8")
        )
        self.assertTrue(payload["ok"], payload["summary"])
        failed = [check for check in payload["checks"] if check["status"] == "failed"]
        self.assertEqual(failed, [])
        names = {check["name"] for check in payload["checks"]}
        for required in (
            "all declared routes rendered",
            "no broken internal links",
            "shared layout renders",
            "header navigation works",
            "no browser console errors",
            "no runtime request reaches the reference site",
        ):
            self.assertIn(required, names)

        routes = result.details["routes"]
        self.assertEqual(len(routes), len(plan["pages"]))
        rendered = {page["route"] for page in payload["pages"]}
        self.assertEqual(rendered, set(routes))


class ApprovalHashBindingTests(PipelineCase):
    """B2.2.2: an approval is an input to analysis, bound to one plan document."""

    def test_no_approval_on_a_commerce_plan_is_blocked(self):
        _, result = self.run_fixture("dukadoll")
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.code, "blocked.needs_user_input")
        self.assertEqual(result.exit_code, 2)
        self.assert_no_project_published()

    def test_valid_bound_approval_reaches_the_full_stack_refusal(self):
        plan = load_fixture("dukadoll")
        approvals = self.write_approvals(approval_entry(plan))
        _, result = self.run_fixture("dukadoll", approvals_path=approvals)
        self.assertEqual(result.status, "refused", result.message)
        self.assertEqual(result.code, "refused.full_stack_not_enabled")
        self.assertEqual(result.exit_code, 3)
        self.assertEqual(result.project_path, "")
        self.assert_no_project_published()
        audit = Path(result.audit_dir)
        decision = json.loads((audit / "decision.json").read_text(encoding="utf-8"))
        self.assertEqual(decision["architecture"], "full_stack")
        self.assertEqual(decision["rule_id"], "R1_COMMERCE_TRANSACTION")
        requests = json.loads((audit / "approval_requests.json").read_text(encoding="utf-8"))
        self.assertEqual(len(requests["approved"]), 1)
        self.assertEqual(requests["rejected"], [])

    def test_missing_plan_hash_is_rejected(self):
        plan = load_fixture("dukadoll")
        approvals = self.write_approvals(approval_entry(plan, plan_sha256=None))
        _, result = self.run_fixture("dukadoll", approvals_path=approvals)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.code, "blocked.approval_rejected")
        self.assertIn("plan_sha256", result.message)
        self.assert_no_project_published()

    def test_malformed_plan_hash_is_rejected(self):
        plan = load_fixture("dukadoll")
        approvals = self.write_approvals(approval_entry(plan, plan_sha256="not-a-hash"))
        _, result = self.run_fixture("dukadoll", approvals_path=approvals)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.code, "blocked.approval_rejected")
        self.assert_no_project_published()

    def test_approval_for_another_plan_of_the_same_host_is_rejected(self):
        """Two plans for one host: Plan A's approval must not authorise Plan B."""
        plan_a = load_fixture("dukadoll")
        plan_b = json.loads(json.dumps(plan_a))
        # A different page set on the identical host: one route is renamed, and
        # every reference to it moves with it, so the plan stays valid.
        page_id, old, new = "page-products-dolls", "/products/dolls/", "/shop/dolls/"
        for page in plan_b["pages"]:
            if page["id"] == page_id:
                page["route"] = new
                if isinstance(page.get("url"), str):
                    page["url"] = page["url"].replace(old, new)
        for route in plan_b.get("routes") or []:
            if route.get("page_id") == page_id:
                route["path"] = new
        for value in (plan_b.get("navigation") or {}).values():
            for item in value if isinstance(value, list) else []:
                if isinstance(item, dict) and item.get("page_id") == page_id:
                    item["route"] = new
        self.assertTrue(validate_plan(plan_b).ok, "the variant plan must stay valid")
        self.assertEqual(plan_b["source"]["origin"], plan_a["source"]["origin"])
        self.assertNotEqual(
            approval_module.plan_sha256(plan_a), approval_module.plan_sha256(plan_b)
        )
        path_b = self.base / "plan_b.json"
        path_b.write_text(json.dumps(plan_b), encoding="utf-8")
        approvals = self.write_approvals(approval_entry(plan_a))

        result = self.run_plan(
            plan_b, path_b, slug="plan-b", approvals_path=approvals
        )
        self.assertEqual(result.status, "blocked", result.message)
        self.assertEqual(result.code, "blocked.approval_rejected")
        self.assertIn("bound to plan", result.message)
        self.assert_no_project_published()

    def test_approval_for_another_host_is_rejected_even_with_the_right_hash(self):
        plan = load_fixture("dukadoll")
        approvals = self.write_approvals(approval_entry(plan, site="https://www.python.org"))
        _, result = self.run_fixture("dukadoll", approvals_path=approvals)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.code, "blocked.approval_rejected")
        self.assertIn("not this reference", result.message)
        self.assert_no_project_published()

    def test_approval_cannot_name_a_resource_its_capability_does_not_own(self):
        plan = load_fixture("dukadoll")
        approvals = self.write_approvals(approval_entry(plan, permitted_resources=["customer"]))
        _, result = self.run_fixture("dukadoll", approvals_path=approvals)
        self.assertEqual(result.code, "blocked.approval_rejected")
        self.assertIn("customer", result.message)
        self.assert_no_project_published()

    def test_a_hand_built_ledger_is_not_an_approval(self):
        plan = load_fixture("dukadoll")
        source = plan["source"]
        entry = approval_entry(plan)
        built = assumption_module.Assumption(
            assumption_id=entry["assumption_id"],
            statement=entry["statement"],
            scope=entry["scope"],
            approved_by="owner",
            approved_at=entry["approved_at"],
            permitted_capabilities=("cap.persistent_cart",),
            permitted_resources=("order",),
            explicit_approval=True,
            site=source["origin"],
        )
        ledger = assumption_module.AssumptionLedger(assumptions=[built])
        bound, _ = approval_module.bind(ledger, plan)
        self.assertEqual(bound.assumptions, [])
        self.assertTrue(any("plan_sha256" in reason for reason in approval_module.rejected(bound)))

    def test_valid_approval_on_an_unchanged_read_only_plan_still_publishes(self):
        plan = load_fixture("python")
        approvals = self.write_approvals(approval_entry(plan))
        _, result = self.run_fixture("python", approvals_path=approvals)
        self.assertEqual(result.status, "ok", result.message)
        self.assertEqual(self.published(), [Path(result.project_path).name])
        requests = json.loads(
            (Path(result.audit_dir) / "approval_requests.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(requests["approved"]), 1)
        self.assertEqual(requests["rejected"], [])


class PublicationSafetyTests(PipelineCase):
    """B2.2.2: nothing that already exists is ever replaced, and the lock excludes."""

    def setUp(self):
        super().setUp()
        self.plan = load_fixture("python")
        if self.plan is None:
            self.skipTest("the python.org fixture is not present")
        self.name = _fast_name(self.plan)
        self.target = self.output_root / self.name

    def run_default(self):
        return self.run_fixture("python")[1]

    def test_existing_empty_directory_is_not_replaced(self):
        self.target.mkdir(parents=True)
        result = self.run_default()
        self.assertEqual(result.status, "refused")
        self.assertEqual(result.code, "refused.output_exists")
        self.assertTrue(self.target.is_dir())
        self.assertEqual(list(self.target.iterdir()), [], "an empty target was filled")
        self.assertEqual(self.staging_entries(), [])

    def test_existing_file_is_not_replaced(self):
        self.output_root.mkdir(parents=True)
        self.target.write_text("original", encoding="utf-8")
        result = self.run_default()
        self.assertEqual(result.code, "refused.output_exists")
        self.assertEqual(self.target.read_text(encoding="utf-8"), "original")
        self.assertEqual(self.staging_entries(), [])

    def test_link_to_a_directory_is_not_replaced(self):
        outside = self.base / "outside"
        outside.mkdir()
        sentinel = outside / "KEEP.txt"
        sentinel.write_text("outside", encoding="utf-8")
        make_link_to_dir(outside, self.target)
        result = self.run_default()
        self.assertEqual(result.status, "refused", result.message)
        self.assertEqual(result.code, "refused.output_exists")
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "outside")
        self.assertEqual(
            self.target.resolve(), outside.resolve(), "the link was replaced by a directory"
        )

    def test_dangling_link_is_not_replaced(self):
        self.output_root.mkdir(parents=True)
        make_dangling_link(self.target)
        self.assertFalse(self.target.exists(), "a dangling link must not exist()")
        self.assertTrue(os.path.lexists(self.target))
        result = self.run_default()
        self.assertEqual(result.status, "refused", result.message)
        self.assertEqual(result.code, "refused.output_exists")
        self.assertTrue(os.path.lexists(self.target), "the dangling link was replaced")
        self.assertFalse(self.target.exists(), "the dangling link was followed and filled")

    def test_target_created_between_check_and_publication_is_not_replaced(self):
        real = safety.publish_directory

        def racy(staged, target):
            # A foreign process claims the name after the pipeline checked it.
            Path(target).mkdir(parents=True)
            return real(staged, target)

        with mock.patch("site_pipeline.safety.publish_directory", side_effect=racy):
            result = self.run_default()
        self.assertEqual(result.status, "refused", result.message)
        self.assertEqual(result.code, "refused.output_exists")
        self.assertEqual(list(self.target.iterdir()), [], "the raced target was written into")
        self.assertEqual(self.staging_entries(), [])

    def test_lock_is_released_after_success(self):
        result = self.run_default()
        self.assertEqual(result.status, "ok", result.message)
        lock = safety.TargetLock(self.output_root, self.name)
        self.assertTrue(lock.acquire(), "the publication lock was not released")
        lock.release()

    def test_lock_is_released_after_failure(self):
        with mock.patch("site_pipeline.pipeline.check_project", return_value=["broken"]):
            result = self.run_default()
        self.assertEqual(result.code, "failed.generation")
        lock = safety.TargetLock(self.output_root, self.name)
        self.assertTrue(lock.acquire(), "the publication lock leaked on failure")
        lock.release()

    def test_a_held_lock_refuses_a_second_publisher(self):
        held = safety.TargetLock(self.output_root, self.name)
        self.assertTrue(held.acquire())
        try:
            result = self.run_default()
        finally:
            held.release()
        self.assertEqual(result.status, "refused")
        self.assertEqual(result.code, "refused.output_locked")
        self.assertEqual(result.exit_code, 3)
        self.assertEqual(self.published(), [])
        self.assertEqual(self.staging_entries(), [])

    def test_each_execution_gets_its_own_staging_directory(self):
        seen = []
        real = __import__("site_pipeline.pipeline", fromlist=["generate_project"]).generate_project

        def record(**kwargs):
            seen.append(kwargs["output_root"])
            return real(**kwargs)

        with mock.patch("site_pipeline.pipeline.generate_project", side_effect=record):
            first = self.run_default()
            self.assertEqual(first.status, "ok", first.message)
            shutil.rmtree(first.project_path)
            second = self.run_default()
        self.assertEqual(second.status, "ok", second.message)
        self.assertEqual(len(seen), 2)
        self.assertNotEqual(seen[0], seen[1], "two executions shared one staging directory")
        self.assertEqual(self.staging_entries(), [])


RUNNER = """
import json, sys, time
from pathlib import Path
import site_pipeline.pipeline as pipeline

_real = pipeline.generate_project

def _slow(**kwargs):
    time.sleep(float(sys.argv[4]))
    return _real(**kwargs)

pipeline.generate_project = _slow
from site_pipeline import ReconstructionConfig, reconstruct_website
from core.website_request import parse_website_request

plan_path = Path(sys.argv[1])
out = Path(sys.argv[2])
audit = Path(sys.argv[3])
plan = json.loads(plan_path.read_text(encoding="utf-8"))
request = parse_website_request(plan["source"]["url"])
result = reconstruct_website(
    request,
    config=ReconstructionConfig(
        output_dir=audit, plan_path=plan_path, output_root=str(out), build=False, verify=False
    ),
    log=lambda message: None,
)
print(result.status + "|" + result.code + "|" + (result.project_path or ""))
"""


def _fast_name(plan):
    from website_inspired.generate import _safe_project_name

    return _safe_project_name(build_brief(plan))


class ConcurrentPublicationTests(PipelineCase):
    """B2.2.2: two processes, one target: one publishes, one refuses, no clobber."""

    def test_two_processes_publish_at_most_one_project(self):
        plan = load_fixture("python")
        if plan is None:
            self.skipTest("the python.org fixture is not present")
        self.output_root.mkdir(parents=True)
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        processes = []
        for index in range(2):
            processes.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        "-c",
                        RUNNER,
                        str(FIXTURES["python"]),
                        str(self.output_root),
                        str(self.base / f"audit-{index}"),
                        "1.5",
                    ],
                    cwd=str(ROOT),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=environment,
                )
            )
        outputs = []
        for process in processes:
            stdout, stderr = process.communicate(timeout=180)
            outputs.append((stdout.strip().splitlines() or [""])[-1])
            self.assertEqual(process.returncode, 0, stderr)

        parsed = [line.split("|") for line in outputs]
        statuses = [item[0] for item in parsed]
        codes = [item[1] for item in parsed]
        self.assertEqual(statuses.count("ok"), 1, outputs)
        self.assertEqual(
            sorted(statuses), ["ok", "refused"], outputs
        )
        self.assertIn(codes[statuses.index("refused")], {"refused.output_locked", "refused.output_exists"})

        published = self.published()
        self.assertEqual(len(published), 1)
        project = self.output_root / published[0]
        self.assertTrue((project / "frontend" / "index.html").is_file())
        self.assertTrue((project / "website_brief.json").is_file())
        self.assertFalse((project / "backend").exists())
        self.assertEqual(self.staging_entries(), [], "an execution left its staging tree behind")

        lock = safety.TargetLock(self.output_root, published[0])
        self.assertTrue(lock.acquire(), "the winner's lock was not released")
        lock.release()


class ArtifactContainmentTests(PipelineCase):
    """B2.2.2: every writer, including screenshots, stays inside the audit root."""

    def setUp(self):
        super().setUp()
        self.plan = load_fixture("python")
        if self.plan is None:
            self.skipTest("the python.org fixture is not present")
        self.audit = self.base / "audit"
        self.audit.mkdir(parents=True)
        self.outside = self.base / "outside.txt"
        self.outside.write_text("outside", encoding="utf-8")

    def test_every_named_writer_refuses_traversal(self):
        for name in (
            "../escaped.json",
            "../../escaped.json",
            str(self.outside),
            "sub/../../escaped.json",
        ):
            with self.assertRaises(artifacts.ArtifactError, msg=name):
                artifacts.write_json(self.audit, name, {"x": 1})
            with self.assertRaises(artifacts.ArtifactError, msg=name):
                artifacts.write_text(self.audit, name, "x")
            with self.assertRaises(artifacts.ArtifactError, msg=name):
                artifacts.assert_target(self.audit, name)
        for name in (*artifacts.PLAN_FILES, *artifacts.SEMANTICS_FILES, *artifacts.BRIEF_FILES):
            artifacts.assert_target(self.audit, name)  # legitimate names still pass
        self.assertEqual(self.outside.read_text(encoding="utf-8"), "outside")
        self.assertFalse((self.base / "escaped.json").exists())

    def test_every_delegated_writer_checks_every_name_it_writes(self):
        """The containment guard is wired into all nine delegated filenames."""
        plan = self.plan
        report = validate_plan(plan)
        analysis = analyze(plan)
        decision = decide(analysis)
        brief = build_brief(plan)
        calls = {
            "write_plan": (lambda: artifacts.write_plan(plan, report, self.audit), artifacts.PLAN_FILES),
            "write_semantics": (
                lambda: artifacts.write_semantics(analysis, decision, self.audit),
                artifacts.SEMANTICS_FILES,
            ),
            "write_brief": (lambda: artifacts.write_brief(brief, self.audit), artifacts.BRIEF_FILES),
        }
        real = artifacts.assert_target
        for label, (call, names) in calls.items():
            with self.subTest(writer=label):
                seen = []

                def record(audit_dir, name):
                    seen.append(name)
                    return real(audit_dir, name)

                with mock.patch("site_pipeline.artifacts.assert_target", side_effect=record):
                    call()
                self.assertEqual(seen, list(names), f"{label} did not check every name")

                # And a refused name aborts the write instead of being written anyway.
                with mock.patch(
                    "site_pipeline.artifacts.assert_target",
                    side_effect=artifacts.ArtifactError("outside"),
                ):
                    with self.assertRaises(artifacts.ArtifactError):
                        call()

    def test_a_link_inside_the_audit_root_cannot_escape(self):
        outside_dir = self.base / "outside-dir"
        outside_dir.mkdir()
        make_link_to_dir(outside_dir, self.audit / "vendor")
        with self.assertRaises(artifacts.ArtifactError):
            artifacts.assert_target(self.audit, "vendor/website_plan.json")
        self.assertEqual(list(outside_dir.iterdir()), [])

    def test_screenshot_directory_cannot_escape(self):
        outside_dir = self.base / "outside-dir"
        outside_dir.mkdir()
        make_link_to_dir(outside_dir, self.audit / "screenshots")
        with self.assertRaises(artifacts.ArtifactError):
            artifacts.ensure_dir(self.audit, "screenshots")
        self.assertEqual(list(outside_dir.iterdir()), [])

    def test_ensure_dir_creates_a_contained_directory(self):
        created = artifacts.ensure_dir(self.audit, "screenshots")
        self.assertTrue(created.is_dir())
        self.assertEqual(created.resolve().parent, self.audit.resolve())


@unittest.skipUnless(SLOW, "set SITE_PIPELINE_SLOW=1 to run the build and browser tier")
class DependencyIndependenceTests(PipelineCase):
    """B2.2.2: a published project installs and builds from its own manifest."""

    def test_published_project_has_no_link_to_the_shared_store(self):
        _, result = self.run_fixture("python", build=True, verify=False)
        self.assertEqual(result.status, "ok", result.message)
        project = Path(result.project_path)
        frontend = project / "frontend"
        self.assertTrue((frontend / "package.json").is_file())
        self.assertTrue((frontend / "dist" / "index.html").is_file(), "the build output is missing")
        self.assertFalse((frontend / "node_modules").exists(), "the published tree links node_modules")
        self.assertFalse((frontend / "node_modules").is_symlink())

        copy = self.base / "independent"
        shutil.copytree(frontend, copy / "frontend")
        npm = shutil.which("npm")
        self.assertIsNotNone(npm, "npm is not on PATH")
        installed = subprocess.run(
            [npm, "install", "--no-audit", "--no-fund"],
            cwd=str(copy / "frontend"),
            capture_output=True,
            text=True,
            timeout=900,
        )
        self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
        built = subprocess.run(
            [npm, "run", "build"],
            cwd=str(copy / "frontend"),
            capture_output=True,
            text=True,
            timeout=900,
        )
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        self.assertTrue((copy / "frontend" / "dist" / "index.html").is_file())


if __name__ == "__main__":
    unittest.main()
