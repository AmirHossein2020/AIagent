import tempfile
import unittest
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agents.file_writer import FileWriterAgent
from agents.backend_generator import BackendGeneratorAgent
from agents.frontend_generator import FrontendGeneratorAgent
from agents.fixer import FixerAgent
from agents.template_generator import TemplateGeneratorAgent
from agents.architecture import ArchitectureAgent
from core.orchestrator import Orchestrator
from core.memory import ProjectMemory
from core.providers.errors import is_permanent_model_error
from core.project_workspace import ProjectWorkspace
from agents.planner import PlannerAgent
from agents.validator import ProjectValidatorAgent
from core.requirements import normalize_requirements
from core.project_contract import ArchitectureContractError, validate_architecture, validate_plan


class RequirementsTests(unittest.TestCase):
    def test_permanent_model_not_found_is_not_retryable(self):
        error = type("ModelError", (), {"status_code": 404, "__str__": lambda self: "model_not_found"})()
        self.assertTrue(is_permanent_model_error(error))
        self.assertFalse(is_permanent_model_error(Exception("temporary timeout")))
    def test_normalizes_known_human_labels_without_guessing(self):
        result = normalize_requirements("Django REST Framework\nDjango\nDRF\ndjango;Django REST Framework\n")
        self.assertEqual(result, "djangorestframework\nDjango\n")

    def test_requirement_normalization_is_idempotent(self):
        normalized = normalize_requirements("Django\nDjango REST Framework\nDRF\ndjango-cors-headers\n")
        self.assertEqual(normalize_requirements(normalized), normalized)
        self.assertEqual(normalized, "Django\ndjangorestframework\ndjango-cors-headers\n")

    def test_rejects_prose_and_writer_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "backend" / "requirements.txt"
            path.parent.mkdir()
            path.write_text("django==5.1.7\n", encoding="utf-8")
            self.assertFalse(FileWriterAgent().write_file(root, "backend/requirements.txt", "A package for Django"))
            self.assertEqual(path.read_text(encoding="utf-8"), "django==5.1.7\n")


class WorkflowTests(unittest.TestCase):
    def test_planner_name_and_user_scope_are_immutable(self):
        plan = validate_plan({"project_name": "Todo Application", "description": "expanded", "backend_tasks": [], "frontend_tasks": []}, "Create a Todo application using Django REST Framework and React.")
        self.assertEqual(plan["description"], "Create a Todo application using Django REST Framework and React.")
        with self.assertRaises(ArchitectureContractError):
            validate_architecture({"project_name": "TaskFlow", "backend_apps": ["accounts"], "frontend_pages": ["Login"]}, plan)

    def test_api_only_contract_has_no_frontend_or_fake_pages(self):
        plan = validate_plan({"project_name": "Notes API", "backend_tasks": ["CRUD"], "frontend_tasks": ["Swagger page"]}, "Create a simple Notes REST API using Django REST Framework.")
        self.assertEqual(plan["project_type"], "api_only")
        self.assertEqual(plan["frontend_tasks"], [])
        with self.assertRaises(ArchitectureContractError):
            validate_architecture({"project_name": "Notes API", "backend_apps": ["notes"], "frontend_pages": ["swagger"]}, plan)

    def test_frontend_only_requires_a_minimal_frontend_architecture(self):
        plan = validate_plan({"project_name": "React Todo Interface", "backend_tasks": [], "frontend_tasks": ["Render hardcoded todos"]}, "Create a simple React Todo interface with hardcoded todo data.")
        with self.assertRaises(ArchitectureContractError):
            validate_architecture({"project_name": "React Todo Interface", "backend_apps": [], "frontend_pages": []}, plan)

    def test_api_only_requires_a_backend_architecture(self):
        plan = validate_plan({"project_name": "Notes API", "backend_tasks": ["CRUD API"], "frontend_tasks": []}, "Create a simple Notes REST API using Django REST Framework.")
        with self.assertRaises(ArchitectureContractError):
            validate_architecture({"project_name": "Notes API", "backend_apps": [], "frontend_pages": []}, plan)

    def test_architecture_schema_rejects_dicts_and_source_code(self):
        plan = validate_plan({"project_name": "React Todo", "backend_tasks": [], "frontend_tasks": ["UI"]}, "Create a simple React Todo interface with hardcoded todo data.")
        with self.assertRaisesRegex(ArchitectureContractError, "frontend_pages must be a list"):
            validate_architecture({"project_name": "React Todo", "backend_apps": [], "frontend_pages": {"TodoPage": "import React"}}, plan)
        with self.assertRaisesRegex(ArchitectureContractError, "backend_apps must be a list"):
            validate_architecture({"project_name": "React Todo", "backend_apps": {"api": "code"}, "frontend_pages": ["TodoPage"]}, plan)
        with self.assertRaisesRegex(ArchitectureContractError, "not source code"):
            validate_architecture({"project_name": "React Todo", "backend_apps": [], "frontend_pages": ["import React from 'react'"], "frontend_components": []}, plan)

    def test_valid_full_stack_architecture_passes(self):
        plan = validate_plan({"project_name": "Todo Stack", "backend_tasks": ["API"], "frontend_tasks": ["UI"]}, "Create a Django and React Todo application.")
        architecture = validate_architecture({"project_name": "Todo Stack", "backend_apps": ["todo"], "frontend_pages": ["TodoPage"], "frontend_components": ["TodoList", "TodoItem"]}, plan)
        self.assertEqual(architecture["frontend_pages"], ["TodoPage"])

    def test_architect_retries_a_malformed_structure_once(self):
        plan = validate_plan({"project_name": "React Todo", "backend_tasks": [], "frontend_tasks": ["UI"]}, "Create a simple React Todo interface with hardcoded todo data.")
        agent = object.__new__(ArchitectureAgent)
        responses = [
            {"project_name": "React Todo", "backend_apps": [], "frontend_pages": {"TodoPage": "import React"}},
            {"project_name": "React Todo", "backend_apps": [], "frontend_pages": ["TodoPage"], "frontend_components": ["TodoList", "TodoItem"]},
        ]
        agent.ai = SimpleNamespace(chat=lambda *args, **kwargs: "response", parse_json=lambda _: responses.pop(0))
        architecture = agent.design(plan)
        self.assertEqual(architecture["frontend_pages"], ["TodoPage"])

    def test_generators_accept_plain_source_without_json_escaping(self):
        parser = object.__new__(BackendGeneratorAgent)
        parser.ai = SimpleNamespace(parse_json=lambda _: {})
        source = "from rest_framework.views import APIView\n\nclass TodoView(APIView):\n    pass"
        self.assertEqual(parser.parse_response(source, "backend/apps/todos/views.py")["content"], source)
        legacy = '{"path":"backend/apps/todos/views.py","content":"' + source + '"'
        self.assertEqual(parser.parse_response(legacy, "backend/apps/todos/views.py")["content"], source)

        frontend_parser = object.__new__(FrontendGeneratorAgent)
        frontend_parser.ai = SimpleNamespace(parse_json=lambda _: {})
        component = "export default function TodoItem() { return <li>Todo</li>; }"
        self.assertEqual(frontend_parser.parse_response(component, "frontend/src/components/TodoItem.jsx")["content"], component)

    def test_fixer_accepts_plain_source_and_validator_targets_traceback_file(self):
        fixer = object.__new__(FixerAgent)
        fixer.ai = SimpleNamespace(parse_json=lambda _: {})
        source = "from django.urls import path\nurlpatterns = []"
        self.assertEqual(fixer.parse_response(source, "backend/config/urls.py")["content"], source)
        backend = Path("C:/tmp/project/backend")
        trace = 'File "C:/tmp/project/backend/manage.py", line 1\nFile "C:/tmp/project/backend/config/urls.py", line 3'
        self.assertEqual(ProjectValidatorAgent._source_scope(backend, trace, "backend/manage.py"), "backend/config/urls.py")

    def test_planner_uses_small_todo_tasks_not_ecommerce_scaffold(self):
        blueprint, tasks = PlannerAgent().create_blueprint({"project_name": "Todo", "description": "Django REST API and React Todo UI"})
        self.assertIn("backend/apps/todo/models.py", blueprint.backend_files)
        self.assertIn("frontend/src/components/TodoItem.jsx", blueprint.frontend_files)
        self.assertNotIn("backend/apps/products/models.py", blueprint.backend_files)
        self.assertFalse(tasks, "The baseline Todo project must come from validated templates.")

    def test_frontend_only_request_does_not_create_backend_tasks(self):
        blueprint, tasks = PlannerAgent().create_blueprint({"project_name": "Todo", "project_type": "frontend_only", "description": "Create a small React Todo UI with 3 components.", "frontend_tasks": ["Build UI"]})
        self.assertFalse(blueprint.backend_files)
        self.assertEqual(len([path for path in blueprint.frontend_files if "/components/" in path]), 3)
        self.assertEqual([task.file_path for task in tasks], ["frontend/src/App.jsx"])

    def test_scope_control_hello_world_is_frontend_only(self):
        plan = validate_plan({"project_name": "Hello", "backend_tasks": [], "frontend_tasks": ["Render greeting"]}, 'Create a minimal React page that displays "Hello World".')
        blueprint, _ = PlannerAgent().create_blueprint(plan)
        self.assertEqual(plan["project_type"], "frontend_only")
        self.assertFalse(blueprint.backend_files)
        self.assertTrue(blueprint.frontend_files)

    def test_frontend_only_reaches_generator_after_template_copy(self):
        plan = validate_plan({"project_name": "React Todo", "backend_tasks": [], "frontend_tasks": ["Render hardcoded todos"]}, "Create a simple React Todo interface with hardcoded todo data.")
        architecture = {"project_name": "React Todo", "backend_apps": [], "frontend_pages": ["TodoPage"], "frontend_components": ["TodoList", "TodoItem"]}
        events = []
        class Template:
            def generate_react(self, workspace): events.append("template")
            def generate_react_app(self, *args, **kwargs): pass
            def generate_docs(self, *args, **kwargs): pass
        class Validator:
            last_error = None
            def validate(self, root, targets, resource=None, contract=None): return True
        class Generator:
            def generate(self, *args):
                events.append("generator")
                return {"path": "frontend/src/App.jsx", "content": "export default function App() { return null; }"}
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            orchestrator = object.__new__(Orchestrator)
            orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
            orchestrator.architecture = SimpleNamespace(design=lambda _: architecture)
            orchestrator.planner = PlannerAgent()
            orchestrator.template_generator = Template()
            orchestrator.validator = Validator()
            orchestrator.memory = ProjectMemory()
            orchestrator.writer = SimpleNamespace(write=lambda *args: True)
            orchestrator.frontend_generator = Generator()
            orchestrator.backend_generator = SimpleNamespace()
            orchestrator.fixer = SimpleNamespace()
            with patch("core.orchestrator.ProjectWorkspace", return_value=workspace):
                self.assertTrue(orchestrator.build_project(plan["description"]))
        self.assertEqual(events, ["template", "generator"])

    def test_orchestrator_does_not_succeed_when_final_frontend_validation_fails(self):
        plan = validate_plan({"project_name": "React Todo", "backend_tasks": [], "frontend_tasks": ["Render todos"]}, "Create a simple React Todo interface with hardcoded todo data.")
        architecture = {"project_name": "React Todo", "backend_apps": [], "frontend_pages": ["TodoPage"], "frontend_components": []}
        class Template:
            def generate_react(self, workspace): pass
            def generate_react_app(self, *args, **kwargs): pass
            def generate_docs(self, *args, **kwargs): pass
        class Validator:
            last_error = "[frontend/build] failed"
            def __init__(self): self.calls = 0
            def validate(self, root, targets, resource=None, contract=None):
                self.calls += 1
                return self.calls < 3
        with tempfile.TemporaryDirectory() as directory:
            orchestrator = object.__new__(Orchestrator)
            orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
            orchestrator.architecture = SimpleNamespace(design=lambda _: architecture)
            orchestrator.planner = PlannerAgent()
            orchestrator.template_generator = Template()
            orchestrator.validator = Validator()
            orchestrator.memory = ProjectMemory()
            orchestrator.writer = SimpleNamespace(write=lambda *args: True)
            orchestrator.frontend_generator = SimpleNamespace(generate=lambda *args: {"path": "frontend/src/App.jsx", "content": "export default function App() { return null; }"})
            orchestrator.backend_generator = SimpleNamespace()
            orchestrator.fixer = SimpleNamespace()
            workspace = SimpleNamespace(root=Path(directory))
            with patch("core.orchestrator.ProjectWorkspace", return_value=workspace):
                self.assertFalse(orchestrator.build_project(plan["description"]))

    def test_frontend_scaffold_uses_only_real_runtime_dependencies(self):
        package = json.loads(Path("templates/react/package.json").read_text(encoding="utf-8"))
        self.assertEqual(set(package["dependencies"]), {"react", "react-dom"})
        self.assertIn("build", package["scripts"])

    def test_react_template_is_generic_and_has_no_application_components(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            TemplateGeneratorAgent().generate_react(workspace)
            app = (workspace.root / "frontend/src/App.jsx").read_text(encoding="utf-8")
            self.assertIn("Generated React App", app)
            self.assertFalse(any((workspace.root / "frontend/src/components").glob("*.jsx")))

    def test_frontend_validator_runs_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frontend = root / "frontend"
            (frontend / "node_modules").mkdir(parents=True)
            (frontend / "src").mkdir()
            (frontend / "src" / "App.jsx").write_text("export default function App() { return null; }", encoding="utf-8")
            (frontend / "package.json").write_text('{"scripts": {"build": "vite build"}}', encoding="utf-8")
            validator = ProjectValidatorAgent()
            calls = []
            validator._command = lambda command, cwd: (calls.append(command) or SimpleNamespace(returncode=0, stdout="", stderr=""))
            with patch("agents.validator.shutil.which", return_value="npm"):
                self.assertTrue(validator.validate_frontend(root))
            self.assertEqual(calls, [["npm", "run", "build"]])

    def test_partial_node_modules_triggers_a_reinstall_before_the_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frontend = root / "frontend"
            (frontend / "node_modules").mkdir(parents=True)
            (frontend / "src").mkdir()
            (frontend / "src" / "App.jsx").write_text("export default function App() { return null; }", encoding="utf-8")
            (frontend / "package.json").write_text('{"scripts": {"build": "vite build"}}', encoding="utf-8")
            validator = ProjectValidatorAgent()
            calls = []
            validator._command = lambda command, cwd, **kwargs: (calls.append(command) or SimpleNamespace(returncode=0, stdout="", stderr=""))

            # `vite` is missing from the leftover node_modules, so the install
            # must run again before the build is trusted.
            def which(name, path=None):
                return None if name == "vite" else "npm"

            with patch("agents.validator.shutil.which", side_effect=which):
                self.assertTrue(validator.validate_frontend(root))
            self.assertEqual(calls[0][:2], ["npm", "install"])
            self.assertEqual(calls[-1], ["npm", "run", "build"])

    def test_frontend_build_failure_returns_false_with_command_details(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frontend = root / "frontend"
            (frontend / "node_modules").mkdir(parents=True)
            (frontend / "src").mkdir()
            (frontend / "src" / "App.jsx").write_text("export default function App() { return null; }", encoding="utf-8")
            (frontend / "package.json").write_text('{"scripts": {"build": "vite build"}}', encoding="utf-8")
            validator = ProjectValidatorAgent()
            validator._command = lambda command, cwd: SimpleNamespace(returncode=2, stdout="build output", stderr="")
            with patch("agents.validator.shutil.which", return_value="npm"):
                self.assertFalse(validator.validate_frontend(root))
            self.assertIn("Command: npm run build", validator.last_error)
            self.assertIn("Exit code: 2", validator.last_error)

    def test_validator_rejects_invalid_manifest_and_classifies_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frontend = root / "frontend"
            frontend.mkdir()
            (frontend / "package.json").write_text("{", encoding="utf-8")
            validator = ProjectValidatorAgent()
            self.assertFalse(validator.validate_frontend(root))
            self.assertEqual(validator.classify_error(validator.last_error), "PACKAGE_JSON_ERROR")
            self.assertEqual(validator.classify_error("Transform failed: Syntax error"), "SYNTAX_ERROR")


if __name__ == "__main__":
    unittest.main()
