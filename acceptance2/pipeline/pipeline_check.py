"""Provider-free end-to-end pipeline check for a multi-resource domain.

Planner, architect and the single-file frontend rewrite are stubbed, so the
deterministic contract path is exercised with real Django checks, a real npm
build and the real runtime smoke test.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

from core.domain import bind_architecture
from core.orchestrator import Orchestrator
from core.project_contract import validate_plan

REQUEST = (
    "Create a shopping website with a Django REST API and a React frontend where "
    "customers browse products grouped by category, add products to a cart, and place orders."
)

PLAN = {
    "project_name": "Shopping Acceptance",
    "project_type": "full_stack",
    "resources": [
        {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "product",
            "fields": [
                {"name": "name", "type": "str", "required": True},
                {"name": "price", "type": "decimal", "required": True},
                {"name": "category", "type": "int", "required": True, "relation": "fk", "related_to": "category"},
            ],
        },
        {
            "name": "cart_item",
            "fields": [
                {"name": "product", "type": "int", "required": True, "relation": "fk", "related_to": "product"},
                {"name": "quantity", "type": "int", "default": 1},
            ],
        },
        {"name": "order", "fields": [{"name": "customer_name", "type": "str", "required": True}]},
        {
            "name": "order_item",
            "fields": [
                {"name": "order", "type": "int", "required": True, "relation": "fk", "related_to": "order"},
                {"name": "product", "type": "int", "required": True, "relation": "fk", "related_to": "product"},
                {"name": "quantity", "type": "int", "default": 1},
            ],
        },
    ],
    "backend_tasks": ["Implement the REST API"],
    "frontend_tasks": ["Implement the interface"],
}


def main():
    plan = validate_plan(PLAN, REQUEST)
    orchestrator = Orchestrator()
    orchestrator.manager = SimpleNamespace(plan_project=lambda _: plan)
    orchestrator.architecture = SimpleNamespace(
        design=lambda plan_: bind_architecture_input(plan_)
    )
    # No model rewrite: the deterministic frontend must survive on its own.
    orchestrator.frontend_generator = SimpleNamespace(generate=lambda *args: {})
    success = orchestrator.build_project(REQUEST)
    print(f"PIPELINE RESULT: {success}")
    return 0 if success else 1


def bind_architecture_input(plan):
    from core.domain import contract_from_plan

    contract = contract_from_plan(plan)
    return {
        "project_name": plan["project_name"],
        "backend_apps": contract.names(),
        "frontend_pages": [resource.page_name for resource in contract.resources],
        "frontend_components": [
            component for resource in contract.resources for component in resource.component_names
        ],
    }


if __name__ == "__main__":
    sys.exit(main())
