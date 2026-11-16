"""The generated React forms must be able to update state and submit.

Browser verification of a generated project found three defects that no
API-level test could see: every text input called `setField(value)` (an
undefined identifier, so typing never reached React), numeric inputs threw a
ReferenceError on the first keystroke, a failed validation left the submit
button disabled forever, and index.html still carried the template's
"Todo App" title.
"""

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from agents.domain_validator import _check_update_handlers
from remediation.tests.support import build_project

RICH_PLAN = {
    "project_name": "Expense Tracker",
    "project_type": "full_stack",
    "description": "Track expenses with categories",
    "resources": [
        {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "expense",
            "fields": [
                {"name": "description", "type": "str", "required": True},
                {"name": "amount", "type": "decimal", "required": True},
                {"name": "quantity", "type": "int"},
                {"name": "notes", "type": "text"},
                {"name": "spent_on", "type": "date", "required": True},
                {"name": "recorded_at", "type": "datetime"},
                {"name": "is_reimbursed", "type": "bool", "default": False},
                {
                    "name": "status",
                    "type": "str",
                    "choices": ["pending", "paid"],
                    "default": "pending",
                },
                {"name": "category", "type": "fk", "related_to": "category", "required": True},
            ],
        },
    ],
}


class GeneratedFrontendBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name)
        cls.contract = build_project(cls.root, RICH_PLAN, backend=False, frontend=True)
        cls.frontend = cls.root / "frontend"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def _form_sources(self):
        return {
            path.name: path.read_text(encoding="utf-8")
            for path in sorted((self.frontend / "src" / "components").glob("*Form.jsx"))
        }

    def test_every_change_handler_reads_the_event(self):
        forms = self._form_sources()
        self.assertTrue(forms, "no generated form components")
        for name, source in forms.items():
            for handler in re.findall(r"onChange=\{[^\n]*\}", source):
                with self.subTest(form=name, handler=handler):
                    self.assertIn("event.target", handler)
                    # `value` alone is an undefined identifier in this scope.
                    self.assertNotRegex(handler, r"set[A-Za-z]+\(\s*value\s*\)")
                    self.assertNotIn("Number(value)", handler)

    def test_state_updates_use_the_typed_value(self):
        """Every control writes through the event, and the payload is typed.

        The form renders the shared FieldControl from ``fieldSchema.js``, so the
        per-field ``setX`` assertions moved to the two files that own them: the
        control must read ``event.target``, and ``fieldValues.js`` must convert
        a numeric input to a number and a checkbox to a boolean.
        """
        schema = (self.frontend / "src" / "fieldSchema.js").read_text(encoding="utf-8")
        for name, field_type in (
            ("description", "str"),
            ("amount", "decimal"),
            ("spent_on", "date"),
            ("is_reimbursed", "bool"),
        ):
            with self.subTest(field=name):
                self.assertIn(f'name: "{name}",', schema)
                self.assertIn(f'type: "{field_type}",', schema)
        controls = (self.frontend / "src" / "fields.jsx").read_text(encoding="utf-8")
        self.assertIn("onChange={(event) => onValue(event.target.value)}", controls)
        self.assertIn("onChange={(event) => onValue(event.target.checked)}", controls)
        values = (self.frontend / "src" / "fieldValues.js").read_text(encoding="utf-8")
        self.assertIn("Number(text)", values)
        self.assertIn("raw === true", values)
        form = self._form_sources()["ExpenseForm.jsx"]
        self.assertIn("onValue={(next) => update(field.name, next)}", form)
        self.assertIn("toPayload(fields, values)", form)

    def test_validation_runs_before_the_form_marks_itself_saving(self):
        for name, source in self._form_sources().items():
            saving_at = source.find("setSaving(true)")
            validation_at = source.find("is required.")
            if validation_at == -1:
                continue
            with self.subTest(form=name):
                self.assertGreater(
                    saving_at,
                    validation_at,
                    "a failed validation would leave the button disabled",
                )
                # The early return must not be trapped inside the try block.
                submit_body = source[source.find("handleSubmit") :]
                self.assertLess(
                    submit_body.find("return;"),
                    submit_body.find("setSaving(true)"),
                )

    def test_document_title_is_the_project_name(self):
        index = (self.frontend / "index.html").read_text(encoding="utf-8")
        self.assertIn("<title>Expense Tracker</title>", index)
        self.assertNotIn("Todo App", index)

    def test_serializer_choices_are_still_rendered(self):
        schema = (self.frontend / "src" / "fieldSchema.js").read_text(encoding="utf-8")
        self.assertIn('name: "status",', schema)
        self.assertIn('choices: ["pending", "paid"]', schema)
        controls = (self.frontend / "src" / "fields.jsx").read_text(encoding="utf-8")
        self.assertIn("field.choices.map((choice) =>", controls)
        self.assertIn("<option key={choice} value={String(choice)}>", controls)

    def test_api_client_accepts_a_record_or_a_plain_id(self):
        """A real-LLM frontend passed the row object, producing 404 [object Object]."""
        source = (self.frontend / "src" / "api.js").read_text(encoding="utf-8")
        self.assertIn("function targetOf(idOrRecord, payload)", source)
        for call in re.findall(r"export function (?:update|delete)\w+\([^)]*\) \{\n(.*?)\n\}", source, re.S):
            with self.subTest(body=call.splitlines()[0]):
                self.assertIn("targetOf(", call)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_api_client_resolves_ids_at_runtime(self):
        source = (self.frontend / "src" / "api.js").read_text(encoding="utf-8")
        script = (
            source.replace('import.meta.env.VITE_API_BASE ?? "/api"', '"/api"')
            + "\nconst calls = [];\n"
            + "globalThis.fetch = async (url, options = {}) => {\n"
            + "  calls.push({ url, method: options.method || \"GET\", body: options.body });\n"
            + "  return { ok: true, status: 200, json: async () => ({ id: 7 }) };\n"
            + "};\n"
            + "await updateExpense({ id: 7, amount: 3 }, { amount: 4 });\n"
            + "await deleteExpense({ id: 7, amount: 3 });\n"
            + "console.log(JSON.stringify(calls));\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            harness = Path(directory) / "api-check.mjs"
            harness.write_text(script, encoding="utf-8")
            result = subprocess.run(
                ["node", str(harness)],
                capture_output=True,
                text=True,
                timeout=120,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertEqual(calls[0]["url"], "/api/expenses/7/")
        self.assertEqual(calls[0]["method"], "PATCH")
        self.assertEqual(json.loads(calls[0]["body"]), {"amount": 4})
        self.assertEqual(calls[1]["url"], "/api/expenses/7/")
        self.assertEqual(calls[1]["method"], "DELETE")


class UpdateHandlerContractTests(unittest.TestCase):
    """A single-parameter onUpdate handler silently discards the user's edit.

    Reproduced in the real-LLM restaurant frontend: the item component called
    onUpdate(item, changes) while `handleUpdateOrder = async (updated)` ignored
    the second argument, so Save re-sent the unchanged record.
    """

    def test_single_parameter_handler_is_rejected(self):
        source = (
            'const handleUpdateOrder = async (updated) => {\n'
            "  await updateOrder(updated);\n"
            "};\n"
            "<OrderList onUpdate={handleUpdateOrder} />\n"
        )
        errors = []
        _check_update_handlers(errors, source)
        self.assertIn("handleUpdateOrder ignores the changed values", " ".join(errors))

    def test_two_parameter_and_inline_handlers_are_accepted(self):
        source = (
            'const handleUpdateOrder = async (id, updates) => {\n'
            "  await updateOrder(id, updates);\n"
            "};\n"
            "<OrderList onUpdate={handleUpdateOrder} />\n"
            'onUpdate={(record, payload) => handleUpdate("order", record, payload)}\n'
        )
        errors = []
        _check_update_handlers(errors, source)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
