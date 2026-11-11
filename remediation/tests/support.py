"""Shared helpers for the remediation regression tests."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.domain_generator import DomainTemplateGeneratorAgent  # noqa: E402
from core.domain import contract_from_plan  # noqa: E402
from core.project_workspace import ProjectWorkspace  # noqa: E402


def build_project(root, plan, backend=True, frontend=True):
    """Generate the deterministic scaffold for a plan into `root`."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    contract = contract_from_plan(plan)
    workspace = ProjectWorkspace(root)
    generator = DomainTemplateGeneratorAgent()
    if backend:
        generator.generate_backend(workspace, contract)
    if frontend:
        generator.generate_frontend(workspace, contract)
    return contract


TODO_PLAN = {
    "project_name": "Todo",
    "project_type": "full_stack",
    "description": "Create a todo application",
    "resources": [
        {
            "name": "task",
            "fields": [
                {"name": "title", "type": "str", "required": True},
                {"name": "completed", "type": "bool", "default": False},
            ],
        }
    ],
}

NOTES_PLAN = {
    "project_name": "Notes",
    "project_type": "full_stack",
    "description": "Create a notes application with tags",
    "resources": [
        {
            "name": "note",
            "fields": [
                {"name": "title", "type": "str", "required": True},
                {"name": "body", "type": "text"},
                {"name": "tags", "type": "m2m", "related_to": "tag"},
            ],
        },
        {"name": "tag", "fields": [{"name": "name", "type": "str", "required": True}]},
    ],
}

SHOPPING_PLAN = {
    "project_name": "Shopping",
    "project_type": "full_stack",
    "description": "Shopping application with carts and orders",
    "resources": [
        {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "product",
            "fields": [
                {"name": "name", "type": "str", "required": True},
                {"name": "price", "type": "decimal", "required": True},
                {"name": "category", "type": "fk", "related_to": "category", "required": True},
            ],
        },
        {"name": "cart", "fields": [{"name": "is_active", "type": "bool", "default": True}]},
        {
            "name": "cart_item",
            "fields": [
                {"name": "cart", "type": "fk", "related_to": "cart", "required": True},
                {"name": "product", "type": "fk", "related_to": "product", "required": True},
                {"name": "quantity", "type": "int", "required": True},
            ],
        },
        {"name": "order", "fields": [{"name": "total_amount", "type": "decimal"}]},
        {
            "name": "order_item",
            "fields": [
                {"name": "order", "type": "fk", "related_to": "order", "required": True},
                {"name": "product", "type": "fk", "related_to": "product", "required": True},
                {"name": "quantity", "type": "int", "required": True},
            ],
        },
    ],
}

INVENTORY_PLAN = {
    "project_name": "Inventory",
    "project_type": "full_stack",
    "description": "Inventory application with suppliers and stock movements",
    "resources": [
        {
            "name": "product",
            "fields": [
                {"name": "sku", "type": "str", "required": True},
                {"name": "price", "type": "decimal", "required": True},
                {"name": "quantity", "type": "int", "required": True},
            ],
        },
        {"name": "supplier", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "stock_movement",
            "fields": [
                {"name": "product", "type": "fk", "related_to": "product", "required": True},
                {"name": "supplier", "type": "fk", "related_to": "supplier"},
                {"name": "quantity", "type": "int", "required": True},
                {"name": "timestamp", "type": "datetime", "required": True},
            ],
        },
    ],
}
