"""Minimal reproduction: multi-resource React scaffold writes Item/List roles swapped.

Runs the deterministic domain frontend generator on a fixed contract (no LLM,
no network) and prints the props each component expects.
"""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agents.domain_generator import DomainTemplateGeneratorAgent  # noqa: E402
from core.domain import contract_from_plan  # noqa: E402
from core.project_workspace import ProjectWorkspace  # noqa: E402

PLAN = {
    "project_name": "Repro Restaurant",
    "project_type": "full_stack",
    "description": (
        "Restaurant ordering application with menu items, categories, customers, "
        "orders and order items."
    ),
    "resources": [
        {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
        {"name": "customer", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "menu_item",
            "fields": [
                {"name": "name", "type": "str", "required": True},
                {"name": "price", "type": "decimal", "required": True},
                {"name": "category", "type": "str", "required": True, "relation": "fk", "related_to": "category"},
            ],
        },
        {
            "name": "order",
            "fields": [
                {"name": "customer", "type": "str", "required": True, "relation": "fk", "related_to": "customer"},
                {"name": "status", "type": "str", "required": True, "choices": ["open", "completed"]},
            ],
        },
        {
            "name": "order_item",
            "fields": [
                {"name": "order", "type": "str", "required": True, "relation": "fk", "related_to": "order"},
                {"name": "menu_item", "type": "str", "required": True, "relation": "fk", "related_to": "menu_item"},
                {"name": "quantity", "type": "int", "required": True},
            ],
        },
    ],
}

TARGET = ROOT / "audit" / "generated_outputs" / "repro_frontend_naming"


def main():
    if TARGET.exists():
        shutil.rmtree(TARGET)
    TARGET.mkdir(parents=True)
    contract = contract_from_plan(PLAN)
    workspace = ProjectWorkspace(TARGET)
    DomainTemplateGeneratorAgent().generate_frontend(workspace, contract)

    print("contract component names per resource:")
    for resource in contract.resources:
        print(f"  {resource.name}: {resource.component_names}")

    print("\nwritten components and their props:")
    components = sorted((TARGET / "frontend" / "src" / "components").glob("*.jsx"))
    for path in components:
        text = path.read_text(encoding="utf-8")
        signature = re.search(r"export default function \w+\(\{([^}]*)\}", text)
        maps = "items.map" in text
        print(f"  {path.name:26} props=({signature.group(1) if signature else '?'}) maps_items={maps}")

    pages = sorted((TARGET / "frontend" / "src" / "pages").glob("*.jsx"))
    print("\npages and the component they render with items= :")
    for path in pages:
        text = path.read_text(encoding="utf-8")
        used = re.search(r"<(\w+) items=\{items\}", text)
        print(f"  {path.name:26} renders <{used.group(1) if used else '?'} items={{items}}>")

    return 0


if __name__ == "__main__":
    sys.exit(main())
