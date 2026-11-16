"""Role contract of the generated React components (defect F1).

A list file must render `items` and import its row component; a row file must
render one `item`; a form file must receive `onCreate`. These tests fail if the
generator ever writes a row renderer into a list file again.
"""

import re
import shutil
import tempfile
import unittest
from pathlib import Path

from remediation.tests.support import (
    INVENTORY_PLAN,
    NOTES_PLAN,
    ROOT,
    SHOPPING_PLAN,
    TODO_PLAN,
    build_project,
)

from agents.domain_generator import DomainTemplateGeneratorAgent


class ComponentRoleTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="roles_"))
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)

    def _assert_roles(self, plan, label):
        root = self.temp / label
        contract = build_project(root, plan)
        components = root / "frontend" / "src" / "components"
        pages = root / "frontend" / "src" / "pages"
        names = []
        for resource in contract.resources:
            form, listing, item = resource.component_names
            names += [form, listing, item]
            form_source = (components / f"{form}.jsx").read_text(encoding="utf-8")
            list_source = (components / f"{listing}.jsx").read_text(encoding="utf-8")
            item_source = (components / f"{item}.jsx").read_text(encoding="utf-8")
            page_source = (pages / f"{resource.page_name}.jsx").read_text(encoding="utf-8")

            self.assertIn(f"export default function {form}(", form_source, label)
            self.assertIn("onCreate", form_source, label)

            self.assertIn(f"export default function {listing}(", list_source, label)
            self.assertIn("items", list_source, label)
            self.assertIn(f'import {item} from "./{item}.jsx"', list_source, label)
            # The list pages the incoming records, but every record must still
            # reach the row component: it maps the visible slice, never a copy.
            self.assertIn("items.slice(", list_source, label)
            self.assertIn("visible.map((item) =>", list_source, label)

            self.assertIn(f"export default function {item}(", item_source, label)
            self.assertRegex(item_source, r"\{ item,", label)
            self.assertNotIn("items.map", item_source, label)
            self.assertNotIn("items.length", item_source, label)

            self.assertIn(f"<{form} onCreate={{onCreate}} />", page_source, label)
            self.assertIn(f"<{listing} items={{items}}", page_source, label)
        self.assertEqual(len(names), len(set(names)), f"{label}: duplicate component names")
        self.assertEqual(
            len(list(components.glob("*.jsx"))), len(names), f"{label}: unexpected component files"
        )

    def test_todo_single_resource_roles(self):
        self._assert_roles(TODO_PLAN, "todo")

    def test_notes_multi_resource_roles(self):
        self._assert_roles(NOTES_PLAN, "notes")

    def test_shopping_multi_resource_roles(self):
        self._assert_roles(SHOPPING_PLAN, "shopping")

    def test_inventory_multi_resource_roles(self):
        self._assert_roles(INVENTORY_PLAN, "inventory")

    def test_list_component_must_not_contain_row_code(self):
        """Regression: swapping the two templates must be detected at write time."""
        root = self.temp / "swap"
        contract = build_project(root, NOTES_PLAN)
        components = root / "frontend" / "src" / "components"
        for resource in contract.resources:
            _, listing, item = resource.component_names
            row = (components / f"{item}.jsx").read_text(encoding="utf-8")
            (components / f"{listing}.jsx").write_text(row, encoding="utf-8")
        with self.assertRaises(ValueError) as caught:
            DomainTemplateGeneratorAgent._assert_component_roles(root / "frontend", contract)
        self.assertIn("is not a list component", str(caught.exception))

    def test_duplicate_component_names_are_rejected(self):
        root = self.temp / "dup"
        contract = build_project(root, NOTES_PLAN)
        contract.resources[0].components = ["NoteForm", "TagList", "NoteItem"]
        contract.resources[1].components = ["TagForm", "TagList", "TagItem"]
        with self.assertRaises(ValueError) as caught:
            DomainTemplateGeneratorAgent._assert_component_roles(root / "frontend", contract)
        self.assertIn("claimed by both", str(caught.exception))

    def test_generated_app_passes_every_component_role_assertion(self):
        """The generator's own assertion must run on every scaffold it writes."""
        source = (ROOT / "agents" / "domain_generator.py").read_text(encoding="utf-8")
        self.assertIn("self._assert_component_roles(destination, contract)", source)
        self.assertIn("form, listing, item = resource.component_names", source)
        self.assertNotIn("form, item, listing = resource.component_names", source)


if __name__ == "__main__":
    unittest.main()
