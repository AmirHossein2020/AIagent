import hashlib
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agents.file_writer import FileWriterAgent
from agents.planner import PlannerAgent
from agents.template_generator import TemplateGeneratorAgent
from core.memory import ProjectMemory
from core.orchestrator import Orchestrator
from core.project_contract import validate_plan
from core.smoke import (
    ContractError,
    FieldSpec,
    ManagedServer,
    ProjectContract,
    SmokeResult,
    SmokeTester,
    load_contract,
)

HAS_DJANGO = importlib.util.find_spec("django") is not None
HAS_NPM = shutil.which("npm") is not None


def build_project(directory, resource="todo", frontend=True):
    workspace = SimpleNamespace(root=Path(directory))
    generator = TemplateGeneratorAgent()
    generator.generate(workspace, resource)
    if frontend:
        generator.generate_react(workspace)
        generator.generate_react_app(workspace, resource, full_stack=True, crud=True)
    return workspace


class FakeServer:
    """Stands in for a managed subprocess in unit tests."""

    instances = []

    def __init__(self, command, cwd, env=None, name="server"):
        self.command = list(command)
        self.cwd = Path(cwd)
        self.name = name
        self.started = False
        self.stopped = False
        self.exit_code = None
        self.log = ""
        FakeServer.instances.append(self)

    def start(self):
        self.started = True
        return self

    def poll(self):
        return self.exit_code

    def log_tail(self, limit=2000):
        return self.log[-limit:]

    def stop(self):
        self.stopped = True


def migrate_ok(*args, **kwargs):
    return SimpleNamespace(returncode=0, stdout="", stderr="")


class ContractTests(unittest.TestCase):
    def test_contract_is_derived_from_the_generated_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = build_project(directory, frontend=False)
            contract = load_contract(workspace.root)
            self.assertEqual(contract.resource, "todo")
            self.assertEqual(contract.app, "todo")
            self.assertEqual(contract.api_path, "api/todo")
            self.assertEqual(contract.collection_path, "/api/todo/")
            self.assertEqual(contract.detail_path(5), "/api/todo/5/")
            self.assertEqual(
                [spec.name for spec in contract.fields],
                ["id", "title", "description", "completed", "created_at"],
            )
            self.assertEqual([spec.name for spec in contract.required_fields], ["title"])
            self.assertEqual(
                {spec.name for spec in contract.writable_fields},
                {"title", "description", "completed"},
            )
            payload = contract.payload()
            self.assertEqual(payload["title"], "Smoke test")
            self.assertIs(payload["completed"], False)
            self.assertEqual(contract.partial_update(), ("title", "Smoke updated"))

    def test_contract_follows_a_different_resource(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = build_project(directory, resource="note", frontend=False)
            contract = load_contract(workspace.root)
            self.assertEqual(contract.api_path, "api/note")
            self.assertEqual(contract.app, "note")

    def test_many_to_many_payload_uses_a_list_of_ids(self):
        contract = ProjectContract(
            resource="note",
            app="note",
            api_path="api/note",
            fields=[
                FieldSpec("title", "str", required=True),
                FieldSpec("tags", "list", related_app="tag", related_model="Tag"),
            ],
        )
        self.assertNotIn("tags", contract.payload())
        contract.fk_values["tags"] = 3
        self.assertEqual(contract.payload()["tags"], [3])
        self.assertEqual(contract.payload(overrides={"tags": 4})["tags"], [4])

    def test_contract_rejects_a_backend_without_an_api_path(self):
        with tempfile.TemporaryDirectory() as directory:
            backend = Path(directory) / "backend" / "config"
            backend.mkdir(parents=True)
            (backend / "urls.py").write_text("urlpatterns = []\n", encoding="utf-8")
            with self.assertRaises(ContractError):
                load_contract(directory)


class SmokeUnitTests(unittest.TestCase):
    def setUp(self):
        FakeServer.instances = []

    def _backend_project(self, directory):
        return build_project(directory, frontend=False)

    def test_startup_timeout_fails_and_stops_the_process(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._backend_project(directory)
            with patch("core.smoke.ManagedServer", FakeServer), patch(
                "core.smoke.subprocess.run", side_effect=migrate_ok
            ), patch.object(SmokeTester, "_wait_until_ready", return_value=(False, "timed out after 60s")):
                result = SmokeTester().run(workspace.root, {"project_type": "api_only"})
            self.assertFalse(result.ok)
            self.assertEqual(result.status_of("backend startup"), "failed")
            self.assertIn("timed out", result.last_error)
            self.assertTrue(all(server.stopped for server in FakeServer.instances))
            self.assertEqual(result.status_of("frontend runtime"), "skipped")

    def test_port_conflict_retries_another_port_and_reports_it(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._backend_project(directory)
            ports = iter([41001, 41002, 41003])

            def ready(self, url, timeout, server):
                return False, "process exited with code 1\nError: That port is already in use."

            with patch("core.smoke.ManagedServer", FakeServer), patch(
                "core.smoke.subprocess.run", side_effect=migrate_ok
            ), patch.object(SmokeTester, "_free_port", side_effect=lambda: next(ports)), patch.object(
                SmokeTester, "_wait_until_ready", ready
            ):
                result = SmokeTester().run(workspace.root, {"project_type": "api_only"})
            self.assertFalse(result.ok)
            self.assertEqual(result.status_of("backend startup"), "failed")
            self.assertEqual(len(FakeServer.instances), SmokeTester.MAX_PORT_ATTEMPTS)
            self.assertEqual(result.ports, [41001, 41002, 41003])
            self.assertTrue(all(server.stopped for server in FakeServer.instances))

    def test_migrate_failure_never_starts_a_server(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._backend_project(directory)
            with patch("core.smoke.ManagedServer", FakeServer), patch(
                "core.smoke.subprocess.run",
                return_value=SimpleNamespace(returncode=1, stdout="", stderr="migration exploded"),
            ):
                result = SmokeTester().run(workspace.root, {"project_type": "api_only"})
            self.assertFalse(result.ok)
            self.assertIn("migration exploded", result.last_error)
            self.assertEqual(FakeServer.instances, [])
            self.assertTrue(result.repair_target.endswith("models.py"))

    def test_managed_server_stops_only_its_own_process(self):
        first = ManagedServer([sys.executable, "-c", "import time; time.sleep(60)"], cwd=".", name="first").start()
        second = ManagedServer([sys.executable, "-c", "import time; time.sleep(60)"], cwd=".", name="second").start()
        try:
            self.assertIsNone(first.poll())
            first.stop()
            self.assertIsNotNone(first.poll())
            self.assertIsNone(second.poll(), "stopping one server must not touch another process")
            first.stop()  # idempotent
        finally:
            second.stop()
        self.assertIsNotNone(second.poll())

    def test_api_only_skips_all_frontend_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = build_project(directory)  # directory has a frontend, plan says api_only

            def fail_start(*args, **kwargs):
                raise AssertionError("frontend must not start for api_only projects")

            with patch.object(SmokeTester, "_start_django", return_value="http://127.0.0.1:1"), patch.object(
                SmokeTester, "_backend_checks", lambda self, url, contract, result: result.add("api list", "passed")
            ), patch.object(SmokeTester, "_start_vite", fail_start):
                result = SmokeTester().run(workspace.root, {"project_type": "api_only"})
            self.assertTrue(result.ok)
            self.assertEqual(result.status_of("frontend runtime"), "skipped")
            self.assertIsNone(result.status_of("frontend startup"))

    def test_frontend_only_skips_backend_and_proxy_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            generator = TemplateGeneratorAgent()
            generator.generate_react(workspace)
            generator.generate_react_app(workspace, "todo", full_stack=False, crud=True)
            (workspace.root / "frontend" / "node_modules").mkdir()

            with patch.object(SmokeTester, "_start_vite", return_value="http://127.0.0.1:2"), patch.object(
                SmokeTester, "_request", return_value=(200, '<div id="root"></div>', {})
            ), patch.object(SmokeTester, "_start_django") as django:
                result = SmokeTester().run(workspace.root, {"project_type": "frontend_only"})
            self.assertFalse(django.called)
            self.assertTrue(result.ok)
            self.assertEqual(result.status_of("backend runtime"), "skipped")
            self.assertEqual(result.status_of("api proxy"), "skipped")
            self.assertIn("no backend", result.checks[-1].detail if result.checks else "")
            self.assertEqual(result.status_of("frontend page"), "passed")

    def test_broken_api_contract_never_starts_a_server(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._backend_project(directory)
            serializers = workspace.root / "backend/apps/todo/serializers.py"
            serializers.write_text("from rest_framework import serializers\n", encoding="utf-8")
            with patch("core.smoke.ManagedServer", FakeServer):
                result = SmokeTester().run(workspace.root, {"project_type": "api_only"})
            self.assertFalse(result.ok)
            self.assertEqual(result.status_of("api contract"), "failed")
            self.assertEqual(FakeServer.instances, [])


class OrchestratorSmokeTests(unittest.TestCase):
    @staticmethod
    def _orchestrator(directory, smoke_runs, fixer=None, validator=None):
        plan = validate_plan(
            {"project_name": "Smoke UI", "frontend_tasks": ["Build the UI"]},
            "Create a simple React Todo interface with hardcoded todo data.",
        )
        architecture = {
            "project_name": "Smoke UI",
            "backend_apps": [],
            "frontend_pages": ["TodoPage"],
            "frontend_components": ["TodoList"],
        }
        scaffold = "export default function App() { return <h1>scaffold</h1>; }\n"
        calls = {"smoke": 0}

        class Template:
            def generate_docs(self, *args, **kwargs):
                pass

            def generate_react(self, workspace):
                (workspace.root / "frontend/src").mkdir(parents=True, exist_ok=True)
                (workspace.root / "frontend/package.json").write_text('{"scripts": {"build": "vite build"}}', encoding="utf-8")
                (workspace.root / "frontend/src/App.jsx").write_text(scaffold, encoding="utf-8")

            def generate_react_app(self, *args, **kwargs):
                pass

        class Validator:
            last_error = None

            def validate(self, root, targets, resource=None, contract=None):
                return True

            def classify_error(self, error):
                return "VALIDATION_ERROR"

        class Smoke:
            def __init__(self):
                self.runs = []

            def run(self, root, plan_):
                calls["smoke"] += 1
                outcome = smoke_runs[min(calls["smoke"] - 1, len(smoke_runs) - 1)]
                self.runs.append(outcome)
                return outcome

        workspace = SimpleNamespace(root=Path(directory))
        orchestrator = object.__new__(Orchestrator)
        orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
        orchestrator.architecture = SimpleNamespace(design=lambda _: architecture)
        orchestrator.planner = PlannerAgent()
        orchestrator.template_generator = Template()
        orchestrator.validator = validator or Validator()
        orchestrator.memory = ProjectMemory()
        orchestrator.writer = FileWriterAgent()
        orchestrator.frontend_generator = SimpleNamespace(
            generate=lambda *args: {"path": "frontend/src/App.jsx", "content": scaffold}
        )
        orchestrator.backend_generator = SimpleNamespace()
        orchestrator.fixer = fixer or SimpleNamespace(fix=lambda *args, **kwargs: {})
        orchestrator.smoke_tester = Smoke()
        return orchestrator, workspace, calls

    def test_smoke_failure_prevents_success(self):
        failure = SmokeResult()
        failure.add("api create", "failed", "POST -> 500", repair_target="frontend/src/App.jsx")
        with tempfile.TemporaryDirectory() as directory:
            orchestrator, workspace, calls = self._orchestrator(directory, [failure])
            with patch("core.orchestrator.ProjectWorkspace", return_value=workspace):
                self.assertFalse(orchestrator.build_project("ui"))
            self.assertEqual(calls["smoke"], 1)

    def test_one_repair_is_attempted_then_success_is_reported(self):
        failure = SmokeResult()
        failure.add("api create", "failed", "POST -> 500", repair_target="frontend/src/App.jsx")
        success = SmokeResult()
        success.add("api create", "passed")
        fixer = SimpleNamespace(
            fix=lambda *args, **kwargs: {
                "path": "frontend/src/App.jsx",
                "content": "export default function App() { return <h1>repaired</h1>; }\n",
            }
        )
        with tempfile.TemporaryDirectory() as directory:
            orchestrator, workspace, calls = self._orchestrator(directory, [failure, success], fixer=fixer)
            with patch("core.orchestrator.ProjectWorkspace", return_value=workspace):
                self.assertTrue(orchestrator.build_project("ui"))
            self.assertEqual(calls["smoke"], 2)
            self.assertIn(
                "repaired",
                (workspace.root / "frontend/src/App.jsx").read_text(encoding="utf-8"),
            )

    def test_identical_smoke_failure_is_not_retried_forever(self):
        failure = SmokeResult()
        failure.add("api create", "failed", "POST -> 500", repair_target="frontend/src/App.jsx")
        fixer = SimpleNamespace(
            fix=lambda *args, **kwargs: {"path": "frontend/src/App.jsx", "content": "export default function App() { return null; }\n"}
        )
        with tempfile.TemporaryDirectory() as directory:
            orchestrator, workspace, calls = self._orchestrator(directory, [failure, failure], fixer=fixer)
            with patch("core.orchestrator.ProjectWorkspace", return_value=workspace):
                self.assertFalse(orchestrator.build_project("ui"))
            self.assertEqual(calls["smoke"], 2)
            self.assertEqual(Orchestrator.MAX_SMOKE_REPAIRS, 1)


@unittest.skipUnless(HAS_DJANGO, "Django is not installed in this interpreter")
class SmokeIntegrationTests(unittest.TestCase):
    """Real Django + Vite runs against a freshly generated project."""

    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.mkdtemp(prefix="smoke-integration-")
        cls.workspace = build_project(cls.directory)
        cls.npm = shutil.which("npm")
        if cls.npm:
            subprocess.run(
                [cls.npm, "install"],
                cwd=cls.workspace.root / "frontend",
                capture_output=True,
                text=True,
                timeout=600,
            )

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.directory, ignore_errors=True)

    @staticmethod
    def _hashes(root):
        digests = {}
        for path in Path(root).rglob("*"):
            if not path.is_file() or "node_modules" in path.parts or "__pycache__" in path.parts:
                continue
            digests[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        return digests

    def test_backend_runtime_crud_on_an_isolated_database(self):
        before = self._hashes(self.workspace.root)
        result = SmokeTester().run(self.workspace.root, {"project_type": "api_only"})
        print("\n" + result.report())
        self.assertTrue(result.ok, result.last_error)
        for name in (
            "api list",
            "api create",
            "api retrieve",
            "api partial update",
            "api replace update",
            "api delete",
            "api delete verification",
            "api invalid input",
            "api missing resource",
        ):
            self.assertEqual(result.status_of(name), "passed", name)
        self.assertEqual(result.status_of("frontend runtime"), "skipped")

        # Isolation: no project database was touched, no source file was edited.
        self.assertFalse((self.workspace.root / "backend/db.sqlite3").exists())
        self.assertEqual(before, self._hashes(self.workspace.root))

    @unittest.skipUnless(HAS_NPM, "npm is not available")
    def test_frontend_proxy_reaches_the_real_backend(self):
        result = SmokeTester().run(self.workspace.root, {"project_type": "full_stack"})
        print("\n" + result.report())
        self.assertTrue(result.ok, result.last_error)
        for name in ("frontend startup", "frontend page", "api proxy list", "api proxy create", "api proxy delete"):
            self.assertEqual(result.status_of(name), "passed", name)

    def test_processes_and_ports_are_released(self):
        result = SmokeTester().run(
            self.workspace.root,
            {"project_type": "full_stack" if self.npm else "api_only"},
        )
        self.assertTrue(result.ok, result.last_error)
        self.assertTrue(result.ports)
        for port in result.ports:
            self.assertTrue(SmokeTester._port_available(port), f"port {port} was not released")


if __name__ == "__main__":
    unittest.main()
