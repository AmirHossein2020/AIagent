"""Request -> plan -> output conformance (defects F8/F9/F11/F12)."""

import shutil
import tempfile
import unittest
from pathlib import Path

from remediation.tests.support import build_project

from agents.domain_validator import validate_domain_conformance
from core.domain import DomainContractError, validate_resources
from core.project_contract import uncovered_request_entities, validate_plan

REQUESTS = {
    "appointment": (
        "Create an appointment booking application with a Django REST API and a React "
        "frontend where customers book services with staff members at a specific start "
        "and end time, and every appointment has a status.",
        [
            {"name": "customer", "fields": [{"name": "name", "type": "str", "required": True}]},
            {"name": "service", "fields": [{"name": "name", "type": "str", "required": True}]},
            {"name": "staff_member", "fields": [{"name": "name", "type": "str", "required": True}]},
            {
                "name": "appointment",
                "fields": [
                    {"name": "customer", "type": "fk", "related_to": "customer", "required": True},
                    {"name": "starts_at", "type": "datetime", "required": True},
                    {"name": "ends_at", "type": "datetime", "required": True},
                ],
            },
        ],
    ),
    "expense": (
        "Create an expense management application where expenses record an amount, the "
        "date they were spent, a category and the payment method used.",
        [
            {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
            {"name": "payment_method", "fields": [{"name": "name", "type": "str", "required": True}]},
            {
                "name": "expense",
                "fields": [
                    {"name": "amount", "type": "decimal", "required": True},
                    {"name": "spent_on", "type": "date", "required": True},
                    {"name": "category", "type": "fk", "related_to": "category", "required": True},
                    {"name": "payment_method", "type": "fk", "related_to": "payment_method"},
                ],
            },
        ],
    ),
    "library": (
        "Create a library management application where books have authors, members "
        "borrow books through loans, and every loan records its due date and return date.",
        [
            {"name": "author", "fields": [{"name": "name", "type": "str", "required": True}]},
            {
                "name": "book",
                "fields": [
                    {"name": "title", "type": "str", "required": True},
                    {"name": "authors", "type": "m2m", "related_to": "author"},
                ],
            },
            {"name": "member", "fields": [{"name": "name", "type": "str", "required": True}]},
            {
                "name": "loan",
                "fields": [
                    {"name": "book", "type": "fk", "related_to": "book", "required": True},
                    {"name": "member", "type": "fk", "related_to": "member", "required": True},
                    {"name": "due_at", "type": "date"},
                    {"name": "returned_at", "type": "date"},
                ],
            },
        ],
    ),
    "project": (
        "Create a project and team management application where projects contain tasks, "
        "team members receive task assignments, tasks have a priority and a due date, "
        "and projects have a status.",
        [
            {"name": "project", "fields": [{"name": "name", "type": "str", "required": True}]},
            {"name": "team_member", "fields": [{"name": "name", "type": "str", "required": True}]},
            {
                "name": "task",
                "fields": [
                    {"name": "project", "type": "fk", "related_to": "project", "required": True},
                    {"name": "priority", "type": "str", "choices": ["low", "high"]},
                ],
            },
            {
                "name": "task_assignment",
                "fields": [
                    {"name": "task", "type": "fk", "related_to": "task", "required": True},
                    {"name": "team_member", "type": "fk", "related_to": "team_member", "required": True},
                ],
            },
        ],
    ),
    "learning": (
        "Create a learning management application where courses contain lessons, "
        "students enrol in courses, and each enrolment has a status.",
        [
            {"name": "course", "fields": [{"name": "title", "type": "str", "required": True}]},
            {
                "name": "lesson",
                "fields": [
                    {"name": "course", "type": "fk", "related_to": "course", "required": True},
                    {"name": "title", "type": "str", "required": True},
                ],
            },
            {"name": "student", "fields": [{"name": "name", "type": "str", "required": True}]},
            {
                "name": "enrollment",
                "fields": [
                    {"name": "course", "type": "fk", "related_to": "course", "required": True},
                    {"name": "student", "type": "fk", "related_to": "student", "required": True},
                ],
            },
        ],
    ),
    "restaurant": (
        "Create a restaurant ordering application where menu items belong to categories, "
        "customers place orders, and each order contains items with a quantity and a unit "
        "price, with an order status.",
        [
            {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
            {"name": "customer", "fields": [{"name": "name", "type": "str", "required": True}]},
            {
                "name": "menu_item",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "price", "type": "decimal", "required": True},
                    {"name": "category", "type": "fk", "related_to": "category", "required": True},
                ],
            },
            {
                "name": "order",
                "fields": [
                    {"name": "customer", "type": "fk", "related_to": "customer", "required": True},
                    {"name": "status", "type": "str", "choices": ["open", "completed"]},
                ],
            },
            {
                "name": "order_item",
                "fields": [
                    {"name": "order", "type": "fk", "related_to": "order", "required": True},
                    {"name": "menu_item", "type": "fk", "related_to": "menu_item", "required": True},
                    {"name": "quantity", "type": "int", "required": True},
                    {"name": "unit_price", "type": "decimal", "required": True},
                ],
            },
        ],
    ),
}


def plan(resources):
    return {"project_name": "Coverage", "resources": resources, "backend_tasks": [], "frontend_tasks": []}


class PlanCoverageTests(unittest.TestCase):
    def test_complete_plans_cover_their_request(self):
        for key, (request, resources) in REQUESTS.items():
            specs = validate_resources(resources, request)
            self.assertEqual(uncovered_request_entities(request, specs), [], key)
            validate_plan(plan(resources), request)

    def test_thin_plan_is_rejected(self):
        request, _ = REQUESTS["library"]
        thin = [{"name": "book", "fields": [{"name": "title", "type": "str", "required": True}]}]
        with self.assertRaises(ValueError) as caught:
            validate_plan(plan(thin), request)
        self.assertIn("does not cover entities", str(caught.exception))

    def test_single_omitted_entity_is_detected(self):
        request, resources = REQUESTS["restaurant"]
        without_orders = [r for r in resources if r["name"] not in {"order", "order_item"}]
        with self.assertRaises(ValueError) as caught:
            validate_plan(plan(without_orders), request)
        self.assertIn("order", str(caught.exception))

    def test_unknown_field_key_is_rejected(self):
        with self.assertRaises(DomainContractError) as caught:
            validate_resources(
                [{"name": "note", "fields": [{"name": "title", "type": "str", "requried": True}]}],
                "notes app",
            )
        self.assertIn("unknown key", str(caught.exception))

    def test_python_keyword_field_is_rejected(self):
        with self.assertRaises(DomainContractError) as caught:
            validate_resources(
                [{"name": "note", "fields": [{"name": "class", "type": "str"}]}], "notes app"
            )
        self.assertIn("Python keyword", str(caught.exception))

    def test_request_without_plural_entities_is_not_penalised(self):
        self.assertEqual(
            uncovered_request_entities(
                "Create a simple notes app", validate_resources(
                    [{"name": "note", "fields": [{"name": "title", "type": "str"}]}], "notes"
                )
            ),
            [],
        )


class FrontendFieldConformanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="frontend_fields_"))
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)

    def test_form_that_drops_a_contract_field_is_reported(self):
        """Forms render from fieldSchema.js, so that is where a field must exist."""
        request, resources = REQUESTS["restaurant"]
        root = self.temp / "restaurant"
        contract = build_project(root, plan(resources))
        schema = root / "frontend" / "src" / "fieldSchema.js"
        schema.write_text(
            schema.read_text(encoding="utf-8").replace('name: "price"', 'name: "unit_cost"'),
            encoding="utf-8",
        )
        errors = validate_domain_conformance(root, contract)
        self.assertTrue(any("price" in error for error in errors), errors)

    def test_row_reading_an_undeclared_field_is_reported(self):
        request, resources = REQUESTS["restaurant"]
        root = self.temp / "restaurant2"
        contract = build_project(root, plan(resources))
        item = root / "frontend" / "src" / "components" / "MenuItemItem.jsx"
        item.write_text(
            item.read_text(encoding="utf-8").replace(
                "<li className=\"item\">", "<li className=\"item\" data-cost={item.unit_cost}>"
            ),
            encoding="utf-8",
        )
        errors = validate_domain_conformance(root, contract)
        self.assertTrue(any("unit_cost" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
