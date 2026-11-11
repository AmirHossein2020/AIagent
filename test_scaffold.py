import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agents.file_writer import FileWriterAgent
from agents.planner import PlannerAgent
from agents.template_generator import TemplateGeneratorAgent
from agents.validator import ProjectValidatorAgent
from core.memory import ProjectMemory
from core.orchestrator import Orchestrator
from core.project_contract import classify_project_type, validate_plan
from core.requirements import normalize_requirements


class ScaffoldContractTests(unittest.TestCase):
    """The generated project must be complete and internally consistent."""

    @staticmethod
    def _full_stack_workspace(directory, resource="todo"):
        workspace = SimpleNamespace(root=Path(directory))
        generator = TemplateGeneratorAgent()
        generator.generate(workspace, resource)
        generator.generate_react(workspace)
        generator.generate_react_app(workspace, resource, full_stack=True, crud=True)
        return workspace

    def test_project_type_matching_uses_whole_words(self):
        self.assertEqual(classify_project_type("Build a simple Django REST API for notes."), "api_only")
        self.assertEqual(classify_project_type("Create a quick React page."), "frontend_only")
        self.assertEqual(classify_project_type("Create a Todo app with Django and React."), "full_stack")

    def test_planner_component_names_follow_the_resource(self):
        plan = validate_plan({"project_name": "Notes", "backend_tasks": ["CRUD"], "frontend_tasks": ["UI"]}, "Create a Notes app with Django and React.")
        blueprint, _ = PlannerAgent().create_blueprint(plan)
        self.assertIn("frontend/src/components/NoteForm.jsx", blueprint.frontend_files)
        self.assertIn("frontend/src/api.js", blueprint.frontend_files)
        self.assertFalse([path for path in blueprint.frontend_files if "Todo" in path])

    def test_api_only_blueprint_has_no_frontend_files(self):
        plan = validate_plan({"project_name": "Notes API", "backend_tasks": ["CRUD"]}, "Create a simple Notes REST API using Django REST Framework.")
        blueprint, tasks = PlannerAgent().create_blueprint(plan)
        self.assertFalse(blueprint.frontend_files)
        self.assertFalse(tasks)
        self.assertIn("backend/apps/note/models.py", blueprint.backend_files)

    def test_backend_scaffold_ships_migrations_and_api_tests(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            TemplateGeneratorAgent().generate(workspace, "todo")
            migration = workspace.root / "backend/apps/todo/migrations/0001_initial.py"
            self.assertTrue(migration.exists())
            self.assertIn("CreateModel", migration.read_text(encoding="utf-8"))
            tests_file = workspace.root / "backend/apps/todo/tests.py"
            self.assertIn("def test_create_list_update_complete_delete", tests_file.read_text(encoding="utf-8"))
            requirements = normalize_requirements((workspace.root / "backend/requirements.txt").read_text(encoding="utf-8"))
            self.assertEqual(requirements, "Django==5.1.7\ndjangorestframework==3.15.2\n")

    def test_full_stack_scaffold_matches_the_backend_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._full_stack_workspace(directory)
            api_source = (workspace.root / "frontend/src/api.js").read_text(encoding="utf-8")
            self.assertIn("/todo/", api_source)
            self.assertIn('method: "POST"', api_source)
            self.assertIn('method: "PATCH"', api_source)
            self.assertIn('method: "DELETE"', api_source)
            self.assertIn("API_BASE", api_source)
            app_source = (workspace.root / "frontend/src/App.jsx").read_text(encoding="utf-8")
            self.assertIn("./api.js", app_source)
            for name in ("TodoForm", "TodoList", "TodoItem"):
                self.assertTrue((workspace.root / f"frontend/src/components/{name}.jsx").exists())
            self.assertIn("./components/TodoForm.jsx", app_source)
            self.assertIn("./components/TodoList.jsx", app_source)
            listing = (workspace.root / "frontend/src/components/TodoList.jsx").read_text(encoding="utf-8")
            self.assertIn("./TodoItem.jsx", listing)
            self.assertTrue(ProjectValidatorAgent().validate_contract(workspace.root))

    def test_contract_rejects_a_frontend_that_skips_the_api_client(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._full_stack_workspace(directory)
            (workspace.root / "frontend/src/App.jsx").write_text("export default function App() { return null; }", encoding="utf-8")
            validator = ProjectValidatorAgent()
            self.assertFalse(validator.validate_contract(workspace.root))
            self.assertIn("api.js", validator.last_error)

    def test_contract_rejects_a_mismatched_api_path(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._full_stack_workspace(directory)
            api_file = workspace.root / "frontend/src/api.js"
            api_file.write_text(api_file.read_text(encoding="utf-8").replace("/todo/", "/tasks/"), encoding="utf-8")
            validator = ProjectValidatorAgent()
            self.assertFalse(validator.validate_contract(workspace.root))
            self.assertIn("/api/todo/", validator.last_error)

    def test_component_prop_contract_catches_a_broken_jsx_wiring(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._full_stack_workspace(directory)
            app_file = workspace.root / "frontend/src/App.jsx"
            app_file.write_text(
                app_file.read_text(encoding="utf-8").replace("<TodoForm onCreate={handleCreate} />", "<TodoForm onSubmit={handleCreate} />"),
                encoding="utf-8",
            )
            validator = ProjectValidatorAgent()
            self.assertFalse(validator.check_component_props(workspace.root, "todo"))
            self.assertIn("onCreate", validator.last_error)
            self.assertTrue(validator.check_component_props(workspace.root, "todo") is False)

    def test_frontend_import_check_catches_a_missing_component(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = self._full_stack_workspace(directory)
            (workspace.root / "frontend/src/components/TodoList.jsx").unlink()
            validator = ProjectValidatorAgent()
            self.assertFalse(validator.check_frontend_imports(workspace.root / "frontend"))
            self.assertIn("missing file", validator.last_error)
            # Repairs must receive the importing file as a workspace-relative
            # path the writer accepts.
            self.assertTrue(validator.last_error.startswith("[frontend/src/App.jsx]"))
            self.assertEqual(Orchestrator._validation_target(validator.last_error), "frontend/src/App.jsx")

    def test_minimal_frontend_request_keeps_the_generic_page(self):
        plan = validate_plan({"project_name": "Hello", "frontend_tasks": ["Render greeting"]}, 'Create a minimal React page that displays "Hello World".')
        self.assertEqual(plan["scaffold"], "minimal")
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            generator = TemplateGeneratorAgent()
            generator.generate_react(workspace)
            generator.generate_react_app(workspace, plan["resource"], full_stack=False, crud=False)
            app_source = (workspace.root / "frontend/src/App.jsx").read_text(encoding="utf-8")
            self.assertIn("Generated React App", app_source)
            self.assertFalse((workspace.root / "frontend/src/api.js").exists())

    def test_frontend_only_crud_scaffold_has_no_api_dependency(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            generator = TemplateGeneratorAgent()
            generator.generate_react(workspace)
            generator.generate_react_app(workspace, "todo", full_stack=False, crud=True)
            self.assertFalse((workspace.root / "frontend/src/api.js").exists())
            app_source = (workspace.root / "frontend/src/App.jsx").read_text(encoding="utf-8")
            self.assertIn("initialItems", app_source)
            self.assertNotIn("./api.js", app_source)

    def test_generated_docs_document_how_to_run_the_project(self):
        plan = validate_plan({"project_name": "Todo Stack", "backend_tasks": ["CRUD"], "frontend_tasks": ["UI"]}, "Create a Todo app with Django and React.")
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            TemplateGeneratorAgent().generate_docs(workspace, plan)
            readme = (workspace.root / "README.md").read_text(encoding="utf-8")
            for command in ("manage.py migrate", "manage.py runserver", "npm install", "npm run dev"):
                self.assertIn(command, readme)
            self.assertTrue((workspace.root / ".gitignore").exists())

    def test_orchestrator_restores_the_scaffold_when_model_output_breaks_the_build(self):
        plan = validate_plan({"project_name": "Todo UI", "frontend_tasks": ["Render todos"]}, "Create a simple React Todo interface with hardcoded todo data.")
        architecture = {"project_name": "Todo UI", "backend_apps": [], "frontend_pages": ["TodoPage"], "frontend_components": ["TodoList"]}
        scaffold = "export default function App() { return <main>scaffold</main>; }"
        broken = "export default function App() { return <main>broken"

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
                content = (Path(root) / "frontend/src/App.jsx").read_text(encoding="utf-8")
                if "broken" in content:
                    self.last_error = "broken frontend"
                    return False
                self.last_error = None
                return True

            def classify_error(self, error):
                return "VALIDATION_ERROR"

        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            orchestrator = object.__new__(Orchestrator)
            orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
            orchestrator.architecture = SimpleNamespace(design=lambda _: architecture)
            orchestrator.planner = PlannerAgent()
            orchestrator.template_generator = Template()
            orchestrator.validator = Validator()
            orchestrator.memory = ProjectMemory()
            orchestrator.writer = FileWriterAgent()
            orchestrator.frontend_generator = SimpleNamespace(generate=lambda *args: {"path": "frontend/src/App.jsx", "content": broken})
            orchestrator.backend_generator = SimpleNamespace()
            orchestrator.fixer = SimpleNamespace(fix=lambda *args, **kwargs: {})
            with patch("core.orchestrator.ProjectWorkspace", return_value=workspace):
                self.assertTrue(orchestrator.build_project(plan["description"]))
            self.assertEqual((workspace.root / "frontend/src/App.jsx").read_text(encoding="utf-8"), scaffold)

    def test_frontend_build_errors_map_back_to_the_source_file(self):
        output = "\nfrontend/src/App.jsx:12:5\nTransform failed: Syntax error"
        self.assertEqual(ProjectValidatorAgent.frontend_source_from_error(output), "frontend/src/App.jsx")
        self.assertEqual(Orchestrator._validation_target("[frontend/build] " + output), "frontend/src/App.jsx")
        self.assertEqual(Orchestrator._validation_target("[contract] frontend/src/App.jsx must use the shared API client"), "frontend/src/App.jsx")


if __name__ == "__main__":
    unittest.main()
