"""Domain-contract regression tests.

These tests cover the failure mode the acceptance runs exposed: a technically
working CRUD application that ignores the requested domain. Every domain below
must keep its own resources, fields and relationships from planning through
generation, static validation and runtime smoke tests.
"""

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from agents.domain_generator import DomainTemplateGeneratorAgent
from agents.domain_validator import validate_domain_conformance
from agents.manager import ManagerAgent
from agents.planner import PlannerAgent
from agents.template_generator import TemplateGeneratorAgent
from agents.validator import ProjectValidatorAgent
from core.domain import (
    ArchitectureContractError,
    DomainContractError,
    bind_architecture,
    contract_from_plan,
    default_resources,
    validate_resources,
)
from core.project_contract import validate_plan
from core.smoke import SmokeTester, load_project_contracts

HAS_DJANGO = importlib.util.find_spec("django") is not None


def planner_plan(name, project_type, resources, description=""):
    return {
        "project_name": name,
        "project_type": project_type,
        "description": description,
        "resources": resources,
        "backend_tasks": ["Implement the REST API"],
        "frontend_tasks": ["Implement the interface"],
    }


TODO = planner_plan(
    "Todo Application",
    "full_stack",
    [
        {
            "name": "task",
            "fields": [
                {"name": "title", "type": "str", "required": True},
                {"name": "description", "type": "text"},
                {"name": "completed", "type": "bool", "default": False},
            ],
        }
    ],
)

SHOPPING = planner_plan(
    "Shopping Website",
    "full_stack",
    [
        {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "product",
            "fields": [
                {"name": "name", "type": "str", "required": True},
                {"name": "price", "type": "decimal", "required": True},
                {
                    "name": "category",
                    "type": "int",
                    "required": True,
                    "relation": "fk",
                    "related_to": "category",
                },
            ],
        },
        {
            "name": "cart_item",
            "fields": [
                {
                    "name": "product",
                    "type": "int",
                    "required": True,
                    "relation": "fk",
                    "related_to": "product",
                },
                {"name": "quantity", "type": "int", "default": 1},
            ],
        },
        {"name": "order", "fields": [{"name": "customer_name", "type": "str", "required": True}]},
        {
            "name": "order_item",
            "fields": [
                {
                    "name": "order",
                    "type": "int",
                    "required": True,
                    "relation": "fk",
                    "related_to": "order",
                },
                {
                    "name": "product",
                    "type": "int",
                    "required": True,
                    "relation": "fk",
                    "related_to": "product",
                },
                {"name": "quantity", "type": "int", "default": 1},
            ],
        },
    ],
)

NOTES = planner_plan(
    "Notes Application",
    "full_stack",
    [
        {
            "name": "note",
            "fields": [
                {"name": "title", "type": "str", "required": True},
                {"name": "content", "type": "text"},
            ],
        }
    ],
)

INVENTORY = planner_plan(
    "Inventory Application",
    "full_stack",
    [
        {
            "name": "product",
            "fields": [
                {"name": "name", "type": "str", "required": True},
                {"name": "sku", "type": "str", "required": True},
                {"name": "price", "type": "decimal", "default": 0},
                {"name": "current_stock", "type": "int", "default": 0},
            ],
        },
        {
            "name": "stock_movement",
            "fields": [
                {
                    "name": "product",
                    "type": "int",
                    "required": True,
                    "relation": "fk",
                    "related_to": "product",
                },
                {"name": "quantity_change", "type": "int", "required": True},
                {"name": "movement_type", "type": "str", "choices": ["in", "out"]},
                {"name": "timestamp", "type": "datetime"},
            ],
        },
    ],
)

DOMAINS = {
    "todo": (TODO, ["task"], {"title", "description", "completed"}),
    "shopping": (SHOPPING, ["category", "product", "cart_item", "order", "order_item"], {"name", "price", "quantity", "customer_name"}),
    "notes": (NOTES, ["note"], {"title", "content"}),
    "inventory": (INVENTORY, ["product", "stock_movement"], {"name", "sku", "price", "current_stock", "quantity_change", "movement_type", "timestamp"}),
}


def generate(project_directory, contract, frontend=True):
    workspace = SimpleNamespace(root=Path(project_directory))
    generator = DomainTemplateGeneratorAgent()
    generator.generate_backend(workspace, contract)
    if frontend:
        generator.generate_frontend(workspace, contract)
    return workspace


class DomainContractTests(unittest.TestCase):
    def test_each_domain_keeps_its_own_resources_and_fields(self):
        for name, (plan, resources, expected_fields) in DOMAINS.items():
            with self.subTest(domain=name):
                contract = contract_from_plan(plan)
                self.assertEqual(contract.names(), resources)
                declared = {field.name for resource in contract.resources for field in resource.fields}
                self.assertTrue(expected_fields.issubset(declared), declared)

    def test_only_the_task_domain_declares_todo_fields(self):
        for name in ("shopping", "notes", "inventory"):
            contract = contract_from_plan(DOMAINS[name][0])
            declared = {field.name for resource in contract.resources for field in resource.fields}
            self.assertNotIn("completed", declared, name)
        todo = contract_from_plan(TODO)
        self.assertIn("completed", {field.name for field in todo.resources[0].fields})

    def test_relationships_are_typed_and_resolved(self):
        contract = contract_from_plan(SHOPPING)
        product = contract.get("product")
        category = next(field for field in product.fields if field.name == "category")
        self.assertEqual(category.relation, "fk")
        self.assertEqual(category.related_to, "category")
        order_item = contract.get("order_item")
        self.assertEqual(
            {field.related_to for field in order_item.fields if field.relation == "fk"},
            {"order", "product"},
        )

    def test_api_paths_are_derived_from_resource_names(self):
        contract = contract_from_plan(SHOPPING)
        self.assertEqual(contract.get("cart_item").api_path, "cart_items")
        self.assertEqual(contract.get("category").api_path, "categories")

    def test_invalid_contracts_are_rejected(self):
        cases = {
            "unknown relation": [{"name": "order", "fields": [{"name": "product", "relation": "fk", "related_to": "product"}]}],
            "reserved field": [{"name": "note", "fields": [{"name": "id", "type": "int"}]}],
            "duplicate resource": [
                {"name": "note", "fields": [{"name": "title", "type": "str"}]},
                {"name": "note", "fields": [{"name": "body", "type": "text"}]},
            ],
            "no fields": [{"name": "note", "fields": []}],
            "bad type": [{"name": "note", "fields": [{"name": "title", "type": "json"}]}],
        }
        for label, resources in cases.items():
            with self.subTest(case=label):
                with self.assertRaises(DomainContractError):
                    validate_resources(resources, "notes")

    def test_foreign_key_cycles_are_rejected(self):
        cyclic = [
            {"name": "a", "fields": [{"name": "b", "relation": "fk", "related_to": "b"}]},
            {"name": "b", "fields": [{"name": "a", "relation": "fk", "related_to": "a"}]},
        ]
        with self.assertRaises(DomainContractError):
            validate_resources(cyclic, "a b")

    def test_required_fields_never_keep_a_contradictory_default(self):
        resources = validate_resources(
            [
                {
                    "name": "task",
                    "fields": [
                        {"name": "title", "type": "str", "required": True, "default": ""},
                        {"name": "completed", "type": "bool", "required": True, "default": False},
                    ],
                }
            ],
            "task",
        )
        self.assertIsNone(resources[0].fields[0].default)
        self.assertIsNone(resources[0].fields[1].default)

    def test_relationship_may_be_written_as_the_field_type(self):
        resources = validate_resources(
            [
                {"name": "supplier", "fields": [{"name": "name", "type": "str", "required": True}]},
                {
                    "name": "product",
                    "fields": [
                        {"name": "sku", "type": "str", "required": True},
                        {"name": "supplier", "type": "fk", "required": True, "related_to": "supplier"},
                    ],
                },
            ],
            "inventory",
        )
        relation = resources[1].fields[1]
        self.assertEqual(relation.relation, "fk")
        self.assertEqual(relation.related_to, "supplier")

    def test_inferred_domain_never_invents_todo_fields(self):
        resources = default_resources("Create a shop that sells books", "shop")
        self.assertEqual([field.name for field in resources[0].fields], ["title"])
        tasks = default_resources("Create a Todo app with Django", "todo")
        self.assertIn("completed", [field.name for field in tasks[0].fields])

    def test_validated_plan_carries_the_domain_and_reports_provenance(self):
        plan = validate_plan(SHOPPING, "Create a shopping website with products and orders.")
        self.assertTrue(plan["domain_planned"])
        self.assertEqual([item["name"] for item in plan["resources"]], DOMAINS["shopping"][1])
        inferred = validate_plan(
            {"project_name": "Shop", "backend_tasks": [], "frontend_tasks": []},
            "Create a shopping website.",
        )
        self.assertFalse(inferred["domain_planned"])
        self.assertEqual([item["name"] for item in inferred["resources"]], ["shopping"])

    def test_out_of_scope_planner_work_is_dropped(self):
        plan = validate_plan(
            {
                "project_name": "Todo",
                "backend_tasks": ["Add token authentication", "Implement CRUD"],
                "frontend_tasks": ["Set up Postman collection"],
            },
            "Create a Todo app with Django and React.",
        )
        self.assertEqual(plan["backend_tasks"], ["Implement CRUD"])
        self.assertEqual(plan["frontend_tasks"], [])
        self.assertTrue(plan["dropped_scope"])


class ArchitectureBindingTests(unittest.TestCase):
    def _architecture(self, plan, apps=None, pages=None, components=None):
        resources = [item["name"] for item in plan["resources"]]
        models = ["".join(part.capitalize() for part in name.split("_")) for name in resources]
        return {
            "project_name": plan["project_name"],
            "backend_apps": apps if apps is not None else resources,
            "frontend_pages": pages if pages is not None else [f"{model}Page" for model in models],
            "frontend_components": components
            if components is not None
            else [f"{model}{suffix}" for model in models for suffix in ("Form", "List", "Item")],
        }

    def test_architecture_names_are_bound_to_each_resource(self):
        contract = contract_from_plan(SHOPPING)
        bound = bind_architecture(contract, self._architecture(SHOPPING))
        self.assertEqual(bound.get("cart_item").page_name, "CartItemPage")
        self.assertEqual(
            bound.get("cart_item").component_names,
            ["CartItemForm", "CartItemList", "CartItemItem"],
        )

    def test_architecture_cannot_add_resources(self):
        contract = contract_from_plan(NOTES)
        architecture = self._architecture(NOTES, apps=["note", "user"])
        with self.assertRaises(ArchitectureContractError):
            bind_architecture(contract, architecture)

    def test_architecture_cannot_add_frontend_surface(self):
        contract = contract_from_plan(NOTES)
        architecture = self._architecture(NOTES)
        architecture["frontend_pages"].append("DashboardPage")
        with self.assertRaises(ArchitectureContractError):
            bind_architecture(contract, architecture)

    def test_missing_resources_are_rejected(self):
        contract = contract_from_plan(SHOPPING)
        architecture = self._architecture(SHOPPING, apps=["category", "product"])
        with self.assertRaises(ArchitectureContractError):
            bind_architecture(contract, architecture)


class DeterministicGenerationTests(unittest.TestCase):
    def test_every_domain_generates_its_own_backend_and_frontend(self):
        for name, (plan, resources, _) in DOMAINS.items():
            with self.subTest(domain=name):
                contract = contract_from_plan(plan)
                with tempfile.TemporaryDirectory() as directory:
                    workspace = generate(directory, contract)
                    root = workspace.root
                    for resource in contract.resources:
                        app = root / "backend" / "apps" / resource.name
                        self.assertTrue((app / "models.py").is_file(), resource.name)
                        models = (app / "models.py").read_text(encoding="utf-8")
                        self.assertIn(f"class {resource.model}(models.Model):", models)
                        for field in resource.fields:
                            self.assertIn(f"{field.name} = models.", models)
                        urls = (root / "backend" / "config" / "urls.py").read_text(encoding="utf-8")
                        self.assertIn(f'api/{resource.api_path}/', urls)
                        self.assertTrue(
                            (root / "frontend" / "src" / "pages" / f"{resource.page_name}.jsx").is_file()
                        )
                    api = (root / "frontend" / "src" / "api.js").read_text(encoding="utf-8")
                    for resource in contract.resources:
                        self.assertIn(f"/{resource.api_path}/", api)
                    self.assertEqual(validate_domain_conformance(root, contract), [])

    def test_non_task_domains_contain_no_todo_fields(self):
        for name in ("shopping", "notes", "inventory"):
            with self.subTest(domain=name):
                contract = contract_from_plan(DOMAINS[name][0])
                with tempfile.TemporaryDirectory() as directory:
                    workspace = generate(directory, contract)
                    for path in list(workspace.root.rglob("*.py")) + list(
                        workspace.root.rglob("*.jsx")
                    ) + list(workspace.root.rglob("*.js")):
                        if "migrations" in path.parts:
                            continue
                        source = path.read_text(encoding="utf-8")
                        self.assertNotIn("completed", source, str(path))
                        # `item__description` is a CSS class; a Todo field would
                        # be read from the record itself.
                        self.assertNotRegex(source, r"\b(item|edit)\.description\b", str(path))

    def test_relationships_are_generated_in_models_and_serializers(self):
        contract = contract_from_plan(INVENTORY)
        with tempfile.TemporaryDirectory() as directory:
            workspace = generate(directory, contract, frontend=False)
            models = (workspace.root / "backend/apps/stock_movement/models.py").read_text(encoding="utf-8")
            self.assertIn('models.ForeignKey("product.Product"', models)
            serializers = (
                workspace.root / "backend/apps/product/serializers.py"
            ).read_text(encoding="utf-8")
            self.assertIn("stock_movements", serializers)
            self.assertIn("StockMovementSerializer", serializers)

    def test_a_todo_scaffold_fails_a_non_todo_domain(self):
        shopping = contract_from_plan(SHOPPING)
        todo_scaffold = TemplateGeneratorAgent
        with tempfile.TemporaryDirectory() as directory:
            workspace = SimpleNamespace(root=Path(directory))
            todo_scaffold().generate(workspace, "product")
            todo_scaffold().generate_react(workspace)
            todo_scaffold().generate_react_app(workspace, "product", full_stack=True, crud=True)
            errors = validate_domain_conformance(workspace.root, shopping)
        self.assertTrue(errors)
        joined = " ".join(errors)
        self.assertIn("missing backend app", joined)

    def test_missing_field_blocks_conformance(self):
        contract = contract_from_plan(NOTES)
        with tempfile.TemporaryDirectory() as directory:
            workspace = generate(directory, contract, frontend=False)
            models = workspace.root / "backend/apps/note/models.py"
            models.write_text(
                models.read_text(encoding="utf-8").replace(
                    "    content = models.TextField(blank=True)\n", ""
                ),
                encoding="utf-8",
            )
            errors = validate_domain_conformance(workspace.root, contract, ("backend",))
        self.assertIn("note: model is missing field 'content'", errors)

    def test_frontend_must_use_the_backend_contract(self):
        contract = contract_from_plan(INVENTORY)
        with tempfile.TemporaryDirectory() as directory:
            workspace = generate(directory, contract)
            api = workspace.root / "frontend/src/api.js"
            api.write_text(
                api.read_text(encoding="utf-8").replace("/stock_movements/", "/movements/"),
                encoding="utf-8",
            )
            errors = validate_domain_conformance(workspace.root, contract, ("frontend",))
        self.assertTrue(any("does not call /api/stock_movements/" in error for error in errors))


class PlannerBlueprintTests(unittest.TestCase):
    def test_blueprint_covers_every_planned_resource(self):
        plan = validate_plan(SHOPPING, "Create a shopping website with Django and React.")
        blueprint, tasks = PlannerAgent().create_blueprint(plan)
        for name in DOMAINS["shopping"][1]:
            self.assertIn(f"backend/apps/{name}/models.py", blueprint.backend_files)
        self.assertIn("frontend/src/api.js", blueprint.frontend_files)
        self.assertIn("frontend/src/pages/OrderItemPage.jsx", blueprint.frontend_files)
        self.assertTrue(tasks)


class ManagerRetryTests(unittest.TestCase):
    class Stub:
        def __init__(self, responses):
            self.responses = list(responses)
            self.prompts = []

        def chat(self, system_prompt, user_prompt, agent):
            self.prompts.append(user_prompt)
            return self.responses.pop(0)

        @staticmethod
        def parse_json(response):
            return json.loads(response)

    def test_manager_retries_when_the_domain_contract_is_invalid(self):
        bad = json.dumps(
            {
                "project_name": "Notes",
                "resources": [{"name": "note", "fields": [{"name": "title", "type": "json"}]}],
                "backend_tasks": [],
                "frontend_tasks": [],
            }
        )
        good = json.dumps(NOTES)
        manager = ManagerAgent()
        manager.ai = self.Stub([bad, good])
        plan = manager.plan_project("Create a notes app with Django and React.")
        self.assertEqual([item["name"] for item in plan["resources"]], ["note"])
        self.assertEqual(len(manager.ai.prompts), 2)
        self.assertIn("rejected", manager.ai.prompts[1])


@unittest.skipUnless(HAS_DJANGO, "Django is not installed in this interpreter")
class DjangoDomainTests(unittest.TestCase):
    def test_every_domain_migrates_and_passes_generated_api_tests(self):
        for name, (plan, _, _) in DOMAINS.items():
            with self.subTest(domain=name):
                contract = contract_from_plan(plan)
                with tempfile.TemporaryDirectory() as directory:
                    workspace = generate(directory, contract, frontend=False)
                    for args in (
                        ["check"],
                        ["makemigrations", "--check", "--dry-run"],
                        ["test", "-v", "0"],
                    ):
                        result = subprocess.run(
                            [sys.executable, "manage.py", *args],
                            cwd=workspace.root / "backend",
                            capture_output=True,
                            text=True,
                        )
                        self.assertEqual(
                            result.returncode,
                            0,
                            f"{name} {' '.join(args)} failed:\n{result.stdout[-2000:]}{result.stderr[-2000:]}",
                        )

    def test_planner_style_required_fields_generate_passing_tests(self):
        planner_contract = contract_from_plan(
            planner_plan(
                "Todo App",
                "full_stack",
                [
                    {
                        "name": "task",
                        "fields": [
                            {"name": "title", "type": "str", "required": True, "default": ""},
                            {"name": "description", "type": "text", "required": True, "default": ""},
                            {"name": "completed", "type": "bool", "required": True, "default": False},
                        ],
                    }
                ],
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = generate(directory, planner_contract, frontend=False)
            result = subprocess.run(
                [sys.executable, "manage.py", "test", "-v", "0"],
                cwd=workspace.root / "backend",
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout[-2000:] + result.stderr[-2000:])

    def test_static_validator_accepts_every_domain(self):
        for name, (plan, _, _) in DOMAINS.items():
            with self.subTest(domain=name):
                contract = contract_from_plan(plan)
                with tempfile.TemporaryDirectory() as directory:
                    workspace = generate(directory, contract, frontend=False)
                    validator = ProjectValidatorAgent()
                    self.assertTrue(
                        validator.validate(
                            workspace.root, ("backend",), contract.resource, contract=contract
                        ),
                        validator.last_error,
                    )


@unittest.skipUnless(HAS_DJANGO, "Django is not installed in this interpreter")
class DomainSmokeTests(unittest.TestCase):
    def _run(self, plan):
        contract = contract_from_plan(plan)
        directory = tempfile.mkdtemp(prefix="domain-smoke-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        workspace = generate(directory, contract, frontend=False)
        return contract, SmokeTester().run(
            workspace.root,
            {"project_type": "api_only", "resources": contract.to_plan()},
        )

    def test_multi_resource_smoke_tests_every_resource_and_relationship(self):
        contract, result = self._run(SHOPPING)
        self.assertTrue(result.ok, result.report())
        for resource in contract.resources:
            self.assertEqual(result.status_of(f"api create ({resource.name})"), "passed")
        self.assertEqual(
            result.status_of("relationship order_item.order"), "passed"
        )
        self.assertEqual(
            result.status_of("relationship order_item.order invalid reference"), "passed"
        )

    def test_smoke_contract_matches_the_plan(self):
        contract, result = self._run(INVENTORY)
        self.assertTrue(result.ok, result.report())
        self.assertEqual(result.status_of("contract (product)"), "passed")
        self.assertEqual(result.status_of("contract (stock_movement)"), "passed")
        parsed = {item.app: item for item in load_project_contracts(self._root(contract))}
        self.assertEqual(set(parsed), set(contract.names()))

    def _root(self, contract):
        directory = tempfile.mkdtemp(prefix="domain-contract-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        return generate(directory, contract, frontend=False).root


if __name__ == "__main__":
    unittest.main()
