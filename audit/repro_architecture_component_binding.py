"""Reproduction: architecture component binding collides for `order` / `order_item`.

`bind_architecture` matches frontend component names with a substring test, so
`order_item` accepts `OrderItem` (which belongs to `order`) as its Item
component. The deterministic frontend generator then writes only 14 of the 15
planned component files, and `OrderItemItem.jsx` never exists.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.domain import bind_architecture, contract_from_plan  # noqa: E402

PLAN = {
    "project_name": "repro",
    "project_type": "full_stack",
    "description": "restaurant ordering with orders and order items",
    "resources": [
        {"name": "category", "fields": [{"name": "name", "type": "str"}]},
        {"name": "customer", "fields": [{"name": "name", "type": "str"}]},
        {"name": "menu_item", "fields": [{"name": "name", "type": "str"}]},
        {"name": "order", "fields": [{"name": "status", "type": "str", "choices": ["open", "completed"]}]},
        {"name": "order_item", "fields": [{"name": "quantity", "type": "int"}]},
    ],
}

ARCHITECTURE = {
    "project_name": "repro",
    "backend_apps": ["category", "customer", "menu_item", "order", "order_item"],
    "frontend_pages": [
        "CategoryPage", "CustomerPage", "MenuItemPage", "OrderPage", "OrderItemPage",
    ],
    "frontend_components": [
        "CategoryForm", "CategoryList", "CategoryItem",
        "CustomerForm", "CustomerList", "CustomerItem",
        "MenuItemForm", "MenuItemList", "MenuItemItem",
        "OrderForm", "OrderList", "OrderItem",
        "OrderItemForm", "OrderItemList", "OrderItemItem",
    ],
}


def main():
    contract = bind_architecture(contract_from_plan(PLAN), ARCHITECTURE)
    planned = []
    for resource in contract.resources:
        print(f"{resource.name:12} -> {resource.component_names}")
        planned += resource.component_names
    duplicates = sorted({name for name in planned if planned.count(name) > 1})
    print(f"components planned: {len(planned)}, unique: {len(set(planned))}")
    print(f"duplicates: {duplicates}")
    print(f"expected file 'OrderItemItem.jsx' planned: {'OrderItemItem' in planned}")
    return 0 if not duplicates and "OrderItemItem" in planned else 1


if __name__ == "__main__":
    sys.exit(main())
