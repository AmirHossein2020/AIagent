"""Deliberate plan-to-output mismatches.

Each test mutates a copy of a deterministically generated project and asserts
that the conformance layer reports the deviation. Nothing here touches the
production repository or an existing acceptance output.
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from agents.domain_generator import DomainTemplateGeneratorAgent
from agents.domain_validator import validate_domain_conformance
from core.domain import bind_architecture, contract_from_plan
from core.orchestrator import Orchestrator
from core.project_contract import validate_plan

REQUEST = (
    "Create a restaurant ordering application with a Django REST API and a React "
    "frontend where menu items belong to categories and orders contain items."
)
RESOURCES = [
    {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
    {
        "name": "menu_item",
        "fields": [
            {"name": "name", "type": "str", "required": True},
            {"name": "price", "type": "decimal", "required": True},
            {"name": "category", "type": "fk", "required": True, "related_to": "category"},
        ],
    },
    {
        "name": "order",
        "fields": [
            {"name": "customer_name", "type": "str", "required": True},
            {"name": "status", "type": "str", "choices": ["open", "paid"], "default": "open"},
        ],
    },
]


def build_fixture(root):
    plan = validate_plan(
        {
            "project_name": "Audit Conformance",
            "resources": RESOURCES,
            "backend_tasks": ["Implement the REST API"],
            "frontend_tasks": ["Implement the interface"],
        },
        REQUEST,
    )
    contract = contract_from_plan(plan)
    bind_architecture(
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
    workspace = SimpleNamespace(root=Path(root))
    generator = DomainTemplateGeneratorAgent()
    generator.generate_backend(workspace, contract)
    generator.generate_frontend(workspace, contract)
    return plan, contract


class ConformanceMismatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "project"
        self.root.mkdir(parents=True)
        self.plan, self.contract = build_fixture(self.root)

    def _errors(self):
        return validate_domain_conformance(self.root, self.contract)

    def test_baseline_fixture_conforms(self):
        self.assertEqual(self._errors(), [])

    def test_missing_resource_is_reported(self):
        shutil.rmtree(self.root / "backend" / "apps" / "menu_item")
        errors = self._errors()
        self.assertTrue(any("menu_item" in error for error in errors), errors)

    def test_missing_field_is_reported(self):
        models = self.root / "backend" / "apps" / "menu_item" / "models.py"
        lines = [line for line in models.read_text(encoding="utf-8").splitlines() if "price =" not in line]
        models.write_text("\n".join(lines) + "\n", encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("price" in error for error in errors), errors)

    def test_removed_relationship_is_reported(self):
        import re as _re

        models = self.root / "backend" / "apps" / "menu_item" / "models.py"
        source = models.read_text(encoding="utf-8")
        source, replaced = _re.subn(
            r"category = models\.ForeignKey\([^\n]*\)",
            "category = models.CharField(max_length=200)",
            source,
        )
        self.assertEqual(replaced, 1, "the FK declaration was not found to mutate")
        models.write_text(source, encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("category" in error for error in errors), errors)

    def test_serializer_field_removed_is_reported(self):
        serializers = self.root / "backend" / "apps" / "menu_item" / "serializers.py"
        source = serializers.read_text(encoding="utf-8")
        source = source.replace('"price", ', "").replace('"price",', "")
        serializers.write_text(source, encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("price" in error for error in errors), errors)

    def test_extra_unrequested_backend_field_is_reported(self):
        models = self.root / "backend" / "apps" / "menu_item" / "models.py"
        source = models.read_text(encoding="utf-8").replace(
            "    created_at = models.DateTimeField(auto_now_add=True)",
            "    priority = models.IntegerField(default=0)\n    created_at = models.DateTimeField(auto_now_add=True)",
        )
        models.write_text(source, encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("priority" in error or "undeclared" in error for error in errors), errors)

    def test_missing_frontend_page_is_reported(self):
        (self.root / "frontend" / "src" / "pages" / "MenuItemPage.jsx").unlink()
        errors = self._errors()
        self.assertTrue(any("MenuItemPage" in error for error in errors), errors)

    def test_missing_api_helper_is_reported(self):
        api = self.root / "frontend" / "src" / "api.js"
        source = api.read_text(encoding="utf-8")
        lines = [line for line in source.splitlines() if "export function createMenuItem" not in line]
        api.write_text("\n".join(lines) + "\n", encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("createMenuItem" in error for error in errors), errors)

    def test_app_shell_that_ignores_a_page_is_reported(self):
        app = self.root / "frontend" / "src" / "App.jsx"
        source = app.read_text(encoding="utf-8").replace("MenuItemPage", "CategoryPage")
        app.write_text(source, encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("MenuItemPage" in error for error in errors), errors)

    def test_frontend_importing_a_missing_export_is_reported(self):
        app = self.root / "frontend" / "src" / "App.jsx"
        source = app.read_text(encoding="utf-8")
        source = source.replace("import {", "import api, {").replace(
            '} from "./api.js";', '} from "./api.js";'
        )
        app.write_text(source, encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("api.js" in error for error in errors), errors)

    def test_frontend_field_that_backend_lacks_is_reported(self):
        form = self.root / "frontend" / "src" / "components" / "MenuItemForm.jsx"
        source = form.read_text(encoding="utf-8")
        # Rename the contract field in the UI only; the backend keeps `price`.
        form.write_text(source.replace("price", "unit_cost"), encoding="utf-8")
        errors = self._errors()
        self.assertTrue(any("price" in error for error in errors), errors)

    def test_renamed_resource_app_is_reported(self):
        (self.root / "backend" / "apps" / "menu_item").rename(
            self.root / "backend" / "apps" / "product"
        )
        errors = self._errors()
        self.assertTrue(any("missing backend app" in error for error in errors), errors)


class OrchestratorNoFalseReadyTests(unittest.TestCase):
    """A planned resource that the generator fails to produce must never be READY."""

    def test_missing_planned_app_fails_the_pipeline(self):
        class SabotagedGenerator(DomainTemplateGeneratorAgent):
            def generate_backend(self, workspace, contract):
                super().generate_backend(workspace, contract)
                shutil.rmtree(workspace.root / "backend" / "apps" / contract.names()[-1],
                              ignore_errors=True)

        plan = validate_plan(
            {
                "project_name": "Audit MissingApp",
                "resources": RESOURCES,
                "backend_tasks": ["Implement the REST API"],
                "frontend_tasks": ["Implement the interface"],
            },
            REQUEST,
        )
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
        orchestrator = Orchestrator()
        orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
        orchestrator.architecture = SimpleNamespace(design=lambda _: architecture)
        orchestrator.frontend_generator = SimpleNamespace(generate=lambda *a, **k: {})
        orchestrator.fixer = SimpleNamespace(fix=lambda *a, **k: {})
        orchestrator.domain_template = SabotagedGenerator()
        with tempfile.TemporaryDirectory() as directory:
            previous = os.getcwd()
            os.chdir(directory)
            try:
                result = orchestrator.build_project(REQUEST)
            finally:
                os.chdir(previous)
        self.assertFalse(result, "a missing planned resource must not produce READY")


if __name__ == "__main__":
    unittest.main()
