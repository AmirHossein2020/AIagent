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
from core.project_workspace import ProjectWorkspace
from agents.planner import PlannerAgent
from agents.validator import ProjectValidatorAgent
from core.requirements import normalize_requirements
from core.project_contract import validate_architecture, validate_plan


class RequirementsTests(unittest.TestCase):
    def test_normalizes_known_human_labels_without_guessing(self):
        result = normalize_requirements("Django REST Framework\nDjango\ndjango;Django REST Framework\n")
        self.assertEqual(result, "djangorestframework\ndjango\n")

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
        architecture = validate_architecture({"project_name": "TaskFlow", "backend_apps": ["accounts"], "frontend_pages": ["Login"]}, plan)
        self.assertEqual(architecture["project_name"], "Todo Application")
        self.assertEqual(architecture["backend_apps"], ["todos"])
        self.assertEqual(architecture["frontend_pages"], ["Todo"])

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
        self.assertIn("backend/apps/todos/models.py", blueprint.backend_files)
        self.assertIn("frontend/src/components/TodoItem.jsx", blueprint.frontend_files)
        self.assertNotIn("backend/apps/products/models.py", blueprint.backend_files)
        self.assertFalse(tasks, "The baseline Todo project must come from validated templates.")

    def test_frontend_only_request_does_not_create_backend_tasks(self):
        blueprint, _ = PlannerAgent().create_blueprint({"project_name": "Todo", "description": "Create a small React Todo UI with 3 components."})
        self.assertFalse(blueprint.backend_files)
        self.assertEqual(len([path for path in blueprint.frontend_files if "/components/" in path]), 3)

    def test_frontend_scaffold_uses_only_real_runtime_dependencies(self):
        package = json.loads(Path("templates/react/package.json").read_text(encoding="utf-8"))
        self.assertEqual(set(package["dependencies"]), {"react", "react-dom"})
        self.assertIn("build", package["scripts"])

    def test_react_template_contains_three_compatible_components(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            TemplateGeneratorAgent().generate_react(workspace)
            app = (workspace.root / "frontend/src/App.jsx").read_text(encoding="utf-8")
            form = (workspace.root / "frontend/src/components/TodoForm.jsx").read_text(encoding="utf-8")
            todo_list = (workspace.root / "frontend/src/components/TodoList.jsx").read_text(encoding="utf-8")
            self.assertIn("onAdd={addTodo}", app)
            self.assertIn("onAdd", form)
            self.assertIn("onDelete", todo_list)

    def test_frontend_validator_runs_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frontend = root / "frontend"
            (frontend / "node_modules").mkdir(parents=True)
            (frontend / "package.json").write_text('{"scripts": {"build": "vite build"}}', encoding="utf-8")
            validator = ProjectValidatorAgent()
            calls = []
            validator._command = lambda command, cwd: (calls.append(command) or SimpleNamespace(returncode=0, stdout="", stderr=""))
            with patch("agents.validator.shutil.which", return_value="npm"):
                self.assertTrue(validator.validate_frontend(root))
            self.assertEqual(calls, [["npm", "run", "build"]])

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
