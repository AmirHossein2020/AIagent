"""Deterministic architecture binding (defect F7)."""

import unittest

from remediation.tests.support import ROOT

from core.domain import (
    ArchitectureContractError,
    _reject_duplicate_surface,
    bind_architecture,
    contract_from_plan,
)

RESTAURANT_PLAN = {
    "project_name": "Restaurant",
    "project_type": "full_stack",
    "description": "Restaurant ordering with orders and order items",
    "resources": [
        {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
        {"name": "customer", "fields": [{"name": "name", "type": "str", "required": True}]},
        {"name": "menu_item", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "order",
            "fields": [
                {"name": "status", "type": "str", "required": True, "choices": ["open", "completed"]}
            ],
        },
        {
            "name": "order_item",
            "fields": [
                {"name": "order", "type": "fk", "related_to": "order", "required": True},
                {"name": "quantity", "type": "int", "required": True},
            ],
        },
    ],
}


def architecture_for(contract):
    return {
        "project_name": "Restaurant",
        "backend_apps": contract.names(),
        "frontend_pages": [resource.page_name for resource in contract.resources],
        "frontend_components": [
            name for resource in contract.resources for name in resource.component_names
        ],
    }


class ArchitectureBindingTests(unittest.TestCase):
    def setUp(self):
        self.contract = contract_from_plan(RESTAURANT_PLAN)
        self.architecture = architecture_for(self.contract)

    def test_overlapping_names_do_not_steal_components(self):
        bound = bind_architecture(self.contract, self.architecture)
        order = bound.get("order")
        order_item = bound.get("order_item")
        self.assertEqual(order.component_names, ["OrderForm", "OrderList", "OrderItem"])
        self.assertEqual(
            order_item.component_names, ["OrderItemForm", "OrderItemList", "OrderItemItem"]
        )
        names = [name for resource in bound.resources for name in resource.component_names]
        self.assertEqual(len(names), len(set(names)))
        self.assertIn("OrderItemItem", names)

    def test_binding_is_idempotent(self):
        first = bind_architecture(contract_from_plan(RESTAURANT_PLAN), self.architecture)
        snapshot = [resource.component_names + [resource.page_name] for resource in first.resources]
        again = bind_architecture(first, self.architecture)
        self.assertEqual(
            [resource.component_names + [resource.page_name] for resource in again.resources],
            snapshot,
        )

    def test_duplicate_surface_is_an_error(self):
        contract = contract_from_plan(RESTAURANT_PLAN)
        contract.resources[3].components = ["OrderForm", "OrderList", "OrderItem"]
        contract.resources[4].components = ["OrderItemForm", "OrderItemList", "OrderItem"]
        with self.assertRaises(ArchitectureContractError) as caught:
            _reject_duplicate_surface(contract)
        self.assertIn("collide", str(caught.exception))

    def test_unrelated_frontend_surface_is_rejected(self):
        architecture = dict(self.architecture)
        architecture["frontend_pages"] = architecture["frontend_pages"] + ["LoginPage"]
        with self.assertRaises(ArchitectureContractError):
            bind_architecture(contract_from_plan(RESTAURANT_PLAN), architecture)

    def test_unknown_component_name_falls_back_to_derived_name(self):
        architecture = dict(self.architecture)
        architecture["frontend_components"] = architecture["frontend_components"] + [
            "OrderItemListPanel"
        ]
        bound = bind_architecture(contract_from_plan(RESTAURANT_PLAN), architecture)
        self.assertEqual(
            bound.get("order_item").component_names,
            ["OrderItemForm", "OrderItemList", "OrderItemItem"],
        )

    def test_architect_spelling_is_preserved_when_exact(self):
        architecture = dict(self.architecture)
        architecture["frontend_components"] = [
            name.replace("OrderItemItem", "OrderLineItem") if name == "OrderItemItem" else name
            for name in architecture["frontend_components"]
        ]
        bound = bind_architecture(contract_from_plan(RESTAURANT_PLAN), architecture)
        # A rename into an unrelated identifier is ignored, never guessed.
        self.assertEqual(
            bound.get("order_item").component_names,
            ["OrderItemForm", "OrderItemList", "OrderItemItem"],
        )

    def test_binding_uses_one_error_class(self):
        from core.project_contract import ArchitectureContractError as ProjectError

        self.assertIs(ProjectError, ArchitectureContractError)

    def test_no_substring_matching_remains(self):
        source = (ROOT / "core" / "domain.py").read_text(encoding="utf-8")
        self.assertNotIn("token in str(name).lower()", source)
        self.assertIn("_name_key", source)


if __name__ == "__main__":
    unittest.main()
