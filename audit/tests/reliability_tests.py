"""Reliability and failure-recovery tests for the audit.

Mocked providers only: no real API calls, no quota use.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from agents.file_writer import FileWriterAgent
from agents.frontend_generator import FrontendGeneratorAgent
from agents.manager import ManagerAgent
from agents.architecture import ArchitectureAgent
from core.ai_client import AIClient
from core.domain import ArchitectureContractError, bind_architecture, contract_from_plan
from core.project_contract import ArchitectureContractError as ProjectArchitectureError
from core.orchestrator import Orchestrator
from core.project_contract import validate_plan
from core.providers.router import AIRouter

REQUEST = "Create a restaurant ordering application with Django and React."
PLAN_BODY = {
    "project_name": "Audit Reliability",
    "project_type": "full_stack",
    "description": REQUEST,
    "resources": [
        {
            "name": "category",
            "fields": [{"name": "name", "type": "str", "required": True}],
        }
    ],
    "backend_tasks": ["Implement the REST API"],
    "frontend_tasks": ["Implement the interface"],
}


class FakeAI:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def chat(self, system_prompt=None, user_prompt=None, agent=None):
        self.calls += 1
        reply = self.replies[min(self.calls - 1, len(self.replies) - 1)]
        if isinstance(reply, Exception):
            raise reply
        return reply

    _extract_json = staticmethod(AIClient._extract_json)
    _escape_controls_in_strings = staticmethod(AIClient._escape_controls_in_strings)

    def parse_json(self, response):
        try:
            return json.loads(response)
        except (TypeError, json.JSONDecodeError):
            return AIClient.parse_json(self, response)


class FakeProvider:
    def __init__(self, name, result):
        self.name = name
        self.model = f"{name}-model"
        self.result = result

    def chat(self, system_prompt, user_prompt):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


class RouterTests(unittest.TestCase):
    def test_five_xx_falls_over_to_the_second_provider(self):
        router = AIRouter()
        router.providers["planner"] = [
            FakeProvider("primary", RuntimeError("500 INTERNAL")),
            FakeProvider("backup", "{\"ok\": true}"),
        ]
        self.assertEqual(router.chat("planner", "s", "u"), "{\"ok\": true}")

    def test_all_providers_failing_raises_a_bounded_error(self):
        router = AIRouter()
        calls = []

        class Counting(FakeProvider):
            def chat(self, system_prompt, user_prompt):
                calls.append(self.name)
                raise TimeoutError("timed out")

        router.providers["planner"] = [Counting("a", None), Counting("b", None)]
        with self.assertRaises(RuntimeError):
            router.chat("planner", "s", "u")
        self.assertEqual(calls, ["a", "b"], "each provider must be tried exactly once")

    def test_rate_limit_falls_over_to_the_second_provider(self):
        router = AIRouter()
        router.providers["planner"] = [
            FakeProvider("primary", RuntimeError("429 Too Many Requests")),
            FakeProvider("backup", "{}"),
        ]
        self.assertEqual(router.chat("planner", "s", "u"), "{}")

    def test_empty_provider_response_is_not_accepted(self):
        router = AIRouter()
        router.providers["planner"] = [
            FakeProvider("primary", "   "),
            FakeProvider("backup", ""),
        ]
        with self.assertRaises(RuntimeError):
            router.chat("planner", "s", "u")


class ManagerRetryTests(unittest.TestCase):
    def _manager(self, replies):
        manager = ManagerAgent()
        manager.ai = FakeAI(replies)
        return manager

    def test_invalid_plan_is_retried_once_and_the_second_plan_is_used(self):
        manager = self._manager(["not json at all", json.dumps(PLAN_BODY)])
        result = manager.plan_project(REQUEST)
        self.assertEqual(result["project_name"], "Audit Reliability")
        self.assertEqual(manager.ai.calls, 2)

    def test_invalid_plan_is_bounded_and_raises(self):
        manager = self._manager(["not json at all"])
        with self.assertRaises(ValueError):
            manager.plan_project(REQUEST)
        self.assertEqual(manager.ai.calls, 2, "planner retries must be bounded")

    def test_invalid_project_name_is_rejected_not_written(self):
        bad = dict(PLAN_BODY, project_name="../escape")
        manager = self._manager([json.dumps(bad)])
        with self.assertRaises(ValueError) as error:
            manager.plan_project(REQUEST)
        self.assertIn("project_name", str(error.exception))

    def test_provider_outage_propagates_and_never_produces_a_plan(self):
        manager = self._manager([RuntimeError("All AI providers failed")])
        with self.assertRaises(RuntimeError):
            manager.plan_project(REQUEST)
        self.assertEqual(manager.ai.calls, 1)

    def test_malformed_json_does_not_crash_the_parser(self):
        client = SimpleNamespace(
            _extract_json=AIClient._extract_json,
            _escape_controls_in_strings=AIClient._escape_controls_in_strings,
        )
        self.assertEqual(AIClient.parse_json(client, "{\"a\": "), {})
        self.assertEqual(AIClient.parse_json(client, ""), {})


class ArchitectureRetryTests(unittest.TestCase):
    def _architecture(self, replies):
        agent = ArchitectureAgent()
        agent.ai = FakeAI(replies)
        return agent

    def test_invalid_architecture_is_retried_and_accepted(self):
        good = json.dumps(
            {
                "project_name": PLAN_BODY["project_name"],
                "backend_apps": ["category"],
                "frontend_pages": ["CategoryPage"],
                "frontend_components": ["CategoryForm", "CategoryList", "CategoryItem"],
            }
        )
        agent = self._architecture(["{}", good])
        plan = validate_plan(PLAN_BODY, REQUEST)
        result = agent.design(plan)
        self.assertEqual(result["backend_apps"], ["category"])
        self.assertEqual(agent.ai.calls, 2)

    def test_invalid_architecture_is_bounded(self):
        agent = self._architecture(["{}"])
        plan = validate_plan(PLAN_BODY, REQUEST)
        with self.assertRaises(ProjectArchitectureError):
            agent.design(plan)
        self.assertEqual(agent.ai.calls, 2)

    def test_architecture_error_is_a_single_class(self):
        """Two same-named exception classes make `except` clauses unreliable."""
        self.assertIs(ArchitectureContractError, ProjectArchitectureError)

    def test_orchestrator_does_not_crash_when_the_architect_provider_fails(self):
        """A provider outage at the architect stage must fail the project, not raise."""
        orchestrator = Orchestrator()
        plan = validate_plan(PLAN_BODY, REQUEST)
        orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
        orchestrator.architecture = SimpleNamespace(
            design=lambda _: (_ for _ in ()).throw(RuntimeError("All AI providers failed"))
        )
        with tempfile.TemporaryDirectory() as directory:
            previous = os.getcwd()
            os.chdir(directory)
            try:
                self.assertFalse(orchestrator.build_project(REQUEST))
            finally:
                os.chdir(previous)


class FrontendTruncationTests(unittest.TestCase):
    def test_truncated_jsx_is_rejected(self):
        agent = FrontendGeneratorAgent()
        truncated = "import React from 'react';\n\nexport default function App() {\n  return (\n    <div>"
        self.assertEqual(agent.parse_response(truncated, "frontend/src/App.jsx"), {})

    def test_complete_jsx_is_accepted(self):
        agent = FrontendGeneratorAgent()
        complete = (
            "import './App.css';\n\nexport default function App() {\n"
            "  return <h1 role=\"alert\">ok</h1>;\n}\n"
        )
        result = agent.parse_response(complete, "frontend/src/App.jsx")
        self.assertEqual(result["path"], "frontend/src/App.jsx")

    def test_empty_response_is_not_written(self):
        agent = FrontendGeneratorAgent()
        self.assertEqual(agent.parse_response("", "frontend/src/App.jsx"), {})


class FileWriterSafetyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.writer = FileWriterAgent()

    def test_path_escape_is_blocked(self):
        for bad in ("../outside.py", "backend/../../outside.py", "/etc/passwd", "C:/Windows/x.py"):
            with self.subTest(path=bad):
                self.assertFalse(self.writer.write(self.root, bad, "x = 1"))

    def test_valid_generated_path_is_written_inside_the_workspace(self):
        expected = self.root / "backend" / "apps" / "x" / "models.py"
        # FileWriterAgent confuses a Path workspace with a workspace object
        # because Path.root exists, so a leak lands at the filesystem root.
        leak = Path(self.root.anchor) / "backend"
        import shutil as _shutil

        self.addCleanup(lambda: _shutil.rmtree(leak, ignore_errors=True))
        self.assertTrue(leak.exists() is False, "filesystem root must be clean before the test")
        self.writer.write(self.root, "backend/apps/x/models.py", "x = 1\n")
        leaked = sorted(str(path) for path in leak.rglob("*")) if leak.exists() else []
        self.assertEqual(leaked, [], f"FileWriterAgent wrote outside the workspace: {leaked}")
        self.assertTrue(expected.is_file(), f"expected {expected}")

    def test_invalid_json_is_blocked(self):
        self.assertFalse(self.writer.write(self.root, "frontend/package.json", "{not json"))
        self.assertFalse((self.root / "frontend" / "package.json").exists())

    def test_empty_content_is_not_written(self):
        self.assertFalse(self.writer.write(self.root, "backend/apps/x/views.py", "   "))


class RepairBoundedTests(unittest.TestCase):
    def test_invalid_repair_result_is_bounded(self):
        orchestrator = Orchestrator()
        calls = {"validate": 0, "fix": 0}

        class FailingValidator:
            last_error = "[contract] broken"

            def validate(self, *args, **kwargs):
                calls["validate"] += 1
                return False

            def classify_error(self, message):
                return "VALIDATION_ERROR"

        class EmptyFixer:
            def fix(self, *args, **kwargs):
                calls["fix"] += 1
                return {}

        orchestrator.validator = FailingValidator()
        orchestrator.fixer = EmptyFixer()
        orchestrator._resource = "audit_resource"
        orchestrator._contract = None
        workspace = SimpleNamespace(root=Path("."))
        context = SimpleNamespace(update=lambda *a, **k: None, get_context=lambda *a, **k: "")
        result = orchestrator._repair_stage(workspace, context, REQUEST, ("backend",))
        self.assertFalse(result)
        self.assertEqual(calls["fix"], 1, "an empty repair must stop the loop")
        self.assertLessEqual(calls["validate"], 3, "the repair loop must be bounded")

    def test_unattributable_runtime_failure_attempts_no_repair(self):
        orchestrator = Orchestrator()
        fixes = []
        orchestrator.fixer = SimpleNamespace(fix=lambda *a, **k: fixes.append(1) or {})
        result = SimpleNamespace(repair_target=None, last_error="unknown", ok=False)
        outcome = orchestrator._repair_runtime_failure(
            SimpleNamespace(root=Path(".")), SimpleNamespace(), REQUEST, {"resource": "x"}, (), result
        )
        self.assertIsNone(outcome)
        self.assertEqual(fixes, [])

    def test_runtime_failure_never_reports_ready(self):
        orchestrator = Orchestrator()
        plan = validate_plan(PLAN_BODY, REQUEST)
        contract = contract_from_plan(plan)
        architecture = bind_architecture(
            contract,
            {
                "project_name": plan["project_name"],
                "backend_apps": contract.names(),
                "frontend_pages": [resource.page_name for resource in contract.resources],
                "frontend_components": [
                    name for resource in contract.resources for name in resource.component_names
                ],
            },
        )

        class PassingValidator:
            last_error = None

            def validate(self, *args, **kwargs):
                return True

            def classify_error(self, message):
                return "VALIDATION_ERROR"

        class FailingSmoke:
            def run(self, root, plan):
                return SimpleNamespace(
                    ok=False,
                    last_error="server did not start",
                    repair_target=None,
                    report=lambda: "SMOKE FAILED",
                    summary=lambda: "FAILED",
                )

        orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
        orchestrator.architecture = SimpleNamespace(design=lambda _: architecture)
        orchestrator.frontend_generator = SimpleNamespace(generate=lambda *a, **k: {})
        orchestrator.validator = PassingValidator()
        orchestrator.smoke_tester = FailingSmoke()
        with tempfile.TemporaryDirectory() as directory:
            previous = os.getcwd()
            os.chdir(directory)
            try:
                result = orchestrator.build_project(REQUEST)
            finally:
                os.chdir(previous)
        self.assertFalse(result)


class NoFalseReadyTests(unittest.TestCase):
    def test_validation_failure_ends_the_pipeline_without_success(self):
        orchestrator = Orchestrator()
        plan = validate_plan(PLAN_BODY, REQUEST)
        contract = contract_from_plan(plan)
        architecture = bind_architecture(
            contract,
            {
                "project_name": plan["project_name"],
                "backend_apps": contract.names(),
                "frontend_pages": [resource.page_name for resource in contract.resources],
                "frontend_components": [
                    name for resource in contract.resources for name in resource.component_names
                ],
            },
        )
        orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
        orchestrator.architecture = SimpleNamespace(design=lambda _: architecture)
        orchestrator.frontend_generator = SimpleNamespace(generate=lambda *a, **k: {})

        class FailingValidator:
            last_error = "[contract] forced failure"

            def validate(self, *args, **kwargs):
                return False

            def classify_error(self, message):
                return "VALIDATION_ERROR"

        orchestrator.validator = FailingValidator()
        # Never call a real provider from an audit test.
        orchestrator.fixer = SimpleNamespace(fix=lambda *args, **kwargs: {})
        with tempfile.TemporaryDirectory() as directory:
            previous = os.getcwd()
            os.chdir(directory)
            try:
                result = orchestrator.build_project(REQUEST)
            finally:
                os.chdir(previous)
        self.assertFalse(result)

    def test_cleanup_only_removes_generated_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            backend = root / "backend"
            (backend / "apps" / "x").mkdir(parents=True)
            (backend / "db.sqlite3").write_text("db", encoding="utf-8")
            (backend / "apps" / "x" / "__pycache__").mkdir()
            (backend / "apps" / "x" / "__pycache__" / "a.pyc").write_text("x")
            keep = backend / "apps" / "x" / "models.py"
            keep.write_text("class X: pass\n", encoding="utf-8")
            outside = root / "notes.txt"
            outside.write_text("keep", encoding="utf-8")
            Orchestrator._clean_backend_artifacts(SimpleNamespace(root=root))
            self.assertFalse((backend / "db.sqlite3").exists())
            self.assertFalse((backend / "apps" / "x" / "__pycache__").exists())
            self.assertTrue(keep.exists())
            self.assertTrue(outside.exists())


if __name__ == "__main__":
    unittest.main()
