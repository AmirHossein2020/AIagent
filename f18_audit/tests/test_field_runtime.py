"""F18: the shared field runtime must be correct before any browser is opened.

Two layers are checked here:

* ``FieldValueRuntimeTests`` executes the generated ``fieldValues.js`` with Node
  under several browser timezones (including a daylight-saving transition) and
  compares the produced instants with Python's ``zoneinfo``.
* ``GeneratedFrontendContractTests`` proves the generated form and inline editor
  use the same control renderer, that no raw-id relationship input or
  comma-separated m2m input is emitted, and that the reliability fixes
  (submit lock, relation reset, field-scoped errors, loading state) are present.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from remediation.tests.support import build_project  # noqa: E402

PLAN = {
    "project_name": "Library Desk",
    "project_type": "full_stack",
    "description": "Track books, authors and tags",
    "resources": [
        {"name": "tag", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "author",
            "fields": [
                {"name": "name", "type": "str", "required": True},
                {"name": "country", "type": "str"},
            ],
        },
        {
            "name": "book",
            "fields": [
                {"name": "title", "type": "str", "required": True},
                {"name": "summary", "type": "text"},
                {"name": "pages", "type": "int"},
                {"name": "price", "type": "decimal", "required": True},
                {"name": "published_year", "type": "int"},
                {"name": "available", "type": "bool", "default": True},
                {
                    "name": "genre",
                    "type": "str",
                    "choices": ["fiction", "history"],
                    "default": "fiction",
                },
                {"name": "shelf", "type": "str", "choices": ["a", "b"]},
                {"name": "added_on", "type": "date"},
                {"name": "checked_at", "type": "datetime"},
                {"name": "author", "type": "fk", "related_to": "author", "required": True},
                {"name": "tags", "type": "m2m", "related_to": "tag"},
            ],
        },
    ],
}

LOCAL_VALUES = [
    # (timezone, local datetime as typed into a datetime-local control)
    ("UTC", "2026-11-16T09:00"),
    ("Asia/Tehran", "2026-11-16T09:00"),
    ("America/New_York", "2026-11-16T09:00"),
    ("America/New_York", "2026-03-08T01:30"),  # before the spring-forward gap
    ("America/New_York", "2026-03-08T03:30"),  # after the spring-forward gap
    ("America/New_York", "2026-07-01T09:00"),  # EDT
    ("Europe/Berlin", "2026-07-01T09:00"),  # CEST
    ("Europe/Berlin", "2026-01-15T09:00"),  # CET
]

HARNESS = r"""
import { pathToFileURL } from "node:url";

const mod = await import(pathToFileURL(process.argv[2]).href);
const values = JSON.parse(process.argv[3]);
const results = [];
for (const entry of values) {
  process.env.TZ = entry.timezone;
  const iso = mod.toApiDateTime(entry.local);
  const roundTrip = mod.toLocalInputValue(iso);
  results.push({ timezone: entry.timezone, local: entry.local, iso, roundTrip });
}
console.log(JSON.stringify(results));
"""


def _expected_iso(timezone, local):
    """The instant Python's zoneinfo gives for the same wall-clock time."""
    moment = datetime.fromisoformat(local).replace(tzinfo=ZoneInfo(timezone))
    return moment.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%S.000Z")


class FieldValueRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name)
        cls.contract = build_project(cls.root, PLAN, backend=False, frontend=True)
        cls.frontend = cls.root / "frontend"
        cls.values_source = (cls.frontend / "src" / "fieldValues.js").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def _run_js(self, body, *args):
        """Run an ES module body against the generated fieldValues.js."""
        with tempfile.TemporaryDirectory() as directory:
            harness_dir = Path(directory)
            (harness_dir / "fieldValues.mjs").write_text(self.values_source, encoding="utf-8")
            (harness_dir / "case.mjs").write_text(body, encoding="utf-8")
            completed = subprocess.run(
                ["node", str(harness_dir / "case.mjs"), str(harness_dir / "fieldValues.mjs"), *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=120,
            )
            if completed.returncode != 0:
                self.fail(f"node failed: {completed.stderr}")
            return json.loads(completed.stdout)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_datetime_instants_match_every_timezone(self):
        payload = [{"timezone": tz, "local": local} for tz, local in LOCAL_VALUES]
        results = self._run_js(HARNESS, json.dumps(payload))
        self.assertEqual(len(results), len(LOCAL_VALUES))
        for entry in results:
            with self.subTest(timezone=entry["timezone"], local=entry["local"]):
                self.assertEqual(entry["iso"], _expected_iso(entry["timezone"], entry["local"]))
                # No double conversion: the same instant renders back to the
                # wall-clock value the user typed.
                self.assertEqual(entry["roundTrip"], entry["local"])

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_payload_normalisation(self):
        body = """
import { pathToFileURL } from "node:url";
const mod = await import(pathToFileURL(process.argv[2]).href);
const fields = [
  { name: "title", type: "str", label: "Title", required: true, choices: [], relation: "", relatedTo: "", default: null },
  { name: "summary", type: "text", label: "Summary", required: false, choices: [], relation: "", relatedTo: "", default: null },
  { name: "pages", type: "int", label: "Pages", required: false, choices: [], relation: "", relatedTo: "", default: null },
  { name: "copies", type: "int", label: "Copies", required: true, choices: [], relation: "", relatedTo: "", default: null },
  { name: "price", type: "decimal", label: "Price", required: false, choices: [], relation: "", relatedTo: "", default: null },
  { name: "available", type: "bool", label: "Available", required: false, choices: [], relation: "", relatedTo: "", default: true },
  { name: "added_on", type: "date", label: "Added on", required: false, choices: [], relation: "", relatedTo: "", default: null },
  { name: "checked_at", type: "datetime", label: "Checked at", required: false, choices: [], relation: "", relatedTo: "", default: null },
  { name: "genre", type: "str", label: "Genre", required: false, choices: ["fiction", "history"], relation: "", relatedTo: "", default: "fiction" },
  { name: "author", type: "fk", label: "Author", required: true, choices: [], relation: "fk", relatedTo: "author", default: null },
  { name: "tags", type: "m2m", label: "Tags", required: false, choices: [], relation: "m2m", relatedTo: "tag", default: null },
];
const optional = {
  title: "Dune",
  summary: "",
  pages: "",
  copies: "2",
  price: "",
  available: false,
  added_on: "",
  checked_at: "",
  genre: "fiction",
  author: 7,
  tags: [],
};
const payload = mod.toPayload(fields, optional);
const zero = mod.toPayload(fields, { ...optional, pages: "0", price: "12.50", available: false, tags: [3, 4] });
const initial = mod.initialValues(fields);
const missing = mod.validateValues(fields, { ...optional, title: "  ", copies: "", author: "" });
const invalid = mod.validateValues(fields, { ...optional, pages: "2.5", price: "abc" });
const decimal = mod.toPayload(fields, { ...optional, price: "12.50" });
const dates = mod.toPayload(fields, { ...optional, added_on: "2026-11-10", checked_at: "2026-11-10T09:00" });
console.log(JSON.stringify({ payload, zero, initial, missing, invalid, decimal, dates }));
"""
        result = self._run_js(body)
        payload = result["payload"]
        self.assertEqual(payload["summary"], "")
        self.assertEqual(payload["pages"], None)
        self.assertEqual(payload["price"], None)
        self.assertEqual(payload["added_on"], None)
        self.assertEqual(payload["checked_at"], None)
        self.assertEqual(payload["tags"], [])
        self.assertIs(payload["available"], False)
        self.assertEqual(payload["author"], 7)
        self.assertEqual(payload["title"], "Dune")

        zero = result["zero"]
        self.assertEqual(zero["pages"], 0)
        self.assertEqual(zero["price"], "12.50")
        self.assertIs(zero["available"], False)
        self.assertEqual(zero["tags"], [3, 4])

        initial = result["initial"]
        self.assertEqual(initial["pages"], "")
        self.assertEqual(initial["added_on"], "")
        self.assertEqual(initial["checked_at"], "")
        self.assertEqual(initial["tags"], [])
        self.assertIs(initial["available"], True)
        self.assertEqual(initial["genre"], "fiction")

        missing = result["missing"]
        self.assertIn("title", missing)
        self.assertIn("copies", missing)
        self.assertIn("author", missing)

        invalid = result["invalid"]
        self.assertIn("pages", invalid)
        self.assertIn("price", invalid)

        self.assertEqual(result["decimal"]["price"], "12.50")
        self.assertEqual(result["dates"]["added_on"], "2026-11-10")
        self.assertTrue(result["dates"]["checked_at"].endswith("Z"))

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_labels_and_field_errors(self):
        body = """
import { pathToFileURL } from "node:url";
const mod = await import(pathToFileURL(process.argv[2]).href);
console.log(JSON.stringify({
  named: mod.labelFor(["name", "country"], { id: 4, name: "Le Guin", country: "US" }),
  partial: mod.labelFor(["name", "country"], { id: 4, name: "Le Guin", country: "" }),
  idFallback: mod.labelFor(["name"], { id: 9 }),
  unnamed: mod.labelFor([], {}),
  datetime: mod.displayValue({ type: "datetime", relation: "", label: "At" }, "2026-11-16T09:00:00Z"),
  blank: mod.displayValue({ type: "str", relation: "", label: "X" }, ""),
  bool: mod.displayValue({ type: "bool", relation: "", label: "B" }, false),
  errors: mod.errorsFrom({ fieldErrors: { price: ["A valid number is required."], tags: "bad" } }),
}));
"""
        result = self._run_js(body)
        self.assertEqual(result["named"], "Le Guin \u00b7 US")
        self.assertEqual(result["partial"], "Le Guin")
        self.assertEqual(result["idFallback"], "#9")
        self.assertEqual(result["unnamed"], "(unnamed)")
        self.assertEqual(result["blank"], "\u2014")
        self.assertEqual(result["bool"], "No")
        self.assertNotEqual(result["datetime"], "2026-11-16T09:00:00Z")
        self.assertEqual(
            result["errors"],
            {"price": "A valid number is required.", "tags": "bad"},
        )


CHOICE_PLAN = {
    "project_name": "Choice Desk",
    "project_type": "full_stack",
    "description": "Tasks with a numeric priority",
    "resources": [
        {"name": "project", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "task",
            "fields": [
                {"name": "title", "type": "str", "required": True},
                {
                    "name": "priority",
                    "type": "int",
                    "required": True,
                    "choices": ["1", "2", "3", "4", "5"],
                },
                {
                    "name": "status",
                    "type": "str",
                    "required": True,
                    "choices": ["todo", "doing", "done"],
                },
                {"name": "project", "type": "fk", "related_to": "project", "required": True},
            ],
        },
    ],
}


class AppShellReachabilityTests(unittest.TestCase):
    """A fresh planner produced a shell with no way to change the active page.

    The app was READY and passed 56 runtime checks while three of its four
    pages were unreachable, so reachability is decided from the shell source.
    """

    @classmethod
    def setUpClass(cls):
        from core.domain import contract_from_plan
        from core.project_contract import validate_plan

        plan = validate_plan(
            {
                "project_name": "Shell Probe",
                "resources": CHOICE_PLAN["resources"],
                "backend_tasks": ["Implement the REST API"],
                "frontend_tasks": ["Implement the interface"],
            },
            "track tasks per project",
        )
        cls.contract = contract_from_plan(plan)
        cls.pages = [resource.page_name for resource in cls.contract.resources]

    def shell(self, body):
        return "\n".join(body)

    def test_shell_without_a_navigation_control_is_rejected(self):
        from core.orchestrator import app_reaches_every_page

        source = self.shell(
            ["const [active, setActive] = useState('project');"]
            + [f"<{page} items={{items}} />" for page in self.pages]
        )
        self.assertFalse(app_reaches_every_page(source, self.contract))

    def test_shell_with_a_navigation_control_is_kept(self):
        from core.orchestrator import app_reaches_every_page

        source = self.shell(
            ["const [active, setActive] = useState('project');"]
            + [f"<{page} items={{items}} />" for page in self.pages]
            + [f"<button onClick={{() => setActive('{page.lower()}')}}>x</button>" for page in self.pages]
        )
        self.assertTrue(app_reaches_every_page(source, self.contract))

    def test_shell_that_renders_every_page_at_once_is_kept(self):
        from core.orchestrator import app_reaches_every_page

        source = self.shell([f"<{page} items={{items}} />" for page in self.pages])
        self.assertTrue(app_reaches_every_page(source, self.contract))

    def test_shell_that_omits_a_page_is_rejected(self):
        from core.orchestrator import app_reaches_every_page

        source = self.shell([f"<{page} items={{items}} />" for page in self.pages[:-1]])
        self.assertFalse(app_reaches_every_page(source, self.contract))

    def test_the_deterministic_shell_is_reachable(self):
        from agents.frontend_runtime import app_source
        from core.orchestrator import app_reaches_every_page

        self.assertTrue(app_reaches_every_page(app_source(self.contract), self.contract))


class NumericChoiceFieldTests(unittest.TestCase):
    """An int field with choices is legal in the contract, so it must survive.

    A fresh planner produced ``priority: int`` with ``1..5``; the model dropped
    the choices and generation failed conformance with "missing its choices".
    """

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name)
        build_project(cls.root, CHOICE_PLAN, backend=True, frontend=True)
        cls.models = (cls.root / "backend" / "apps" / "task" / "models.py").read_text(encoding="utf-8")
        cls.migration = (
            cls.root / "backend" / "apps" / "task" / "migrations" / "0001_initial.py"
        ).read_text(encoding="utf-8")
        cls.tests_source = (cls.root / "backend" / "apps" / "task" / "tests.py").read_text(
            encoding="utf-8"
        )

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_model_keeps_integer_choices(self):
        self.assertIn('choices=[(1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5")]', self.models)
        self.assertIn('choices=[("todo", "todo")', self.models)

    def test_migration_keeps_integer_choices(self):
        self.assertIn("priority", self.migration)
        self.assertIn('choices=[(1, "1")', self.migration)

    def test_generated_test_uses_a_valid_choice(self):
        self.assertIn('"priority": \'1\'', self.tests_source)

    def test_generated_backend_tests_pass(self):
        completed = subprocess.run(
            [sys.executable, "manage.py", "test", "apps.task", "-v", "0"],
            cwd=self.root / "backend",
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


class GeneratedFrontendContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name)
        cls.contract = build_project(cls.root, PLAN, backend=False, frontend=True)
        cls.src = cls.root / "frontend" / "src"
        cls.book_form = (cls.src / "components" / "BookForm.jsx").read_text(encoding="utf-8")
        cls.book_item = (cls.src / "components" / "BookItem.jsx").read_text(encoding="utf-8")
        cls.book_list = (cls.src / "components" / "BookList.jsx").read_text(encoding="utf-8")
        cls.schema = (cls.src / "fieldSchema.js").read_text(encoding="utf-8")
        cls.fields_jsx = (cls.src / "fields.jsx").read_text(encoding="utf-8")
        cls.values_js = (cls.src / "fieldValues.js").read_text(encoding="utf-8")
        cls.crud = (cls.src / "crud.js").read_text(encoding="utf-8")
        cls.api = (cls.src / "api.js").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_form_and_item_share_one_renderer(self):
        self.assertIn('import { FieldControl } from "../fields.jsx"', self.book_form)
        self.assertIn('import { FieldControl, FieldValue } from "../fields.jsx"', self.book_item)
        self.assertIn("const fields = FIELDS.book", self.book_form)
        self.assertIn("const fields = FIELDS.book", self.book_item)

    def test_schema_carries_every_field_and_relation(self):
        for name in ("title", "summary", "pages", "price", "available", "genre", "shelf",
                     "added_on", "checked_at", "author", "tags"):
            with self.subTest(field=name):
                self.assertIn(f'name: "{name}"', self.schema)
        self.assertIn('relation: "fk"', self.schema)
        self.assertIn('relation: "m2m"', self.schema)
        self.assertIn("listAuthors", self.schema)
        self.assertIn("listTags", self.schema)
        self.assertIn('book: "books"', self.schema)

    def test_no_raw_id_relationship_inputs(self):
        for source in (self.book_form, self.book_item, self.fields_jsx):
            self.assertNotIn("ID of an existing", source)
            self.assertNotIn("comma separated", source)
        self.assertIn("<select", self.fields_jsx)
        self.assertIn('type="checkbox"', self.fields_jsx)

    def test_relation_options_come_from_the_related_api(self):
        self.assertIn("RELATED_API = {", self.schema)
        self.assertIn("author: listAuthors", self.schema)
        self.assertIn("loadRelations(resource)", self.fields_jsx)
        self.assertIn("invalidateRelations(resource)", self.crud)
        self.assertIn("Retry", self.fields_jsx)

    def test_submit_is_locked_synchronously(self):
        self.assertIn("const submitting = useRef(false)", self.book_form)
        self.assertIn("if (submitting.current) {", self.book_form)
        self.assertLess(
            self.book_form.find("submitting.current = true"),
            self.book_form.find("await onCreate("),
        )
        self.assertIn("submitting.current = false", self.book_form)
        self.assertIn("const acting = useRef(false)", self.book_item)

    def test_form_resets_relations_after_create(self):
        self.assertIn("setValues(initialValues(fields))", self.book_form)
        self.assertIn("function fieldInitial(field)", self.values_js)
        self.assertIn('if (field.relation === "m2m")', self.values_js)

    def test_field_errors_are_scoped_and_not_duplicated(self):
        self.assertIn("errorsFrom(", self.book_form)
        self.assertIn("errors[field.name]", self.book_form)
        self.assertIn('className="field__error"', self.fields_jsx)
        self.assertIn("aria-invalid", self.fields_jsx)
        self.assertIn("Object.keys(fieldErrors).length", self.book_form)
        self.assertIn("error.fieldErrors = fieldErrors(data)", self.api)
        self.assertIn("non_field_errors", self.api)

    def test_list_reports_loading_and_paginates(self):
        self.assertIn("useResourceStatus", self.book_list)
        self.assertIn("Loading records", self.book_list)
        self.assertIn("PAGE_SIZE = 50", self.book_list)
        self.assertIn("Page {current + 1} of {pages}", self.book_list)
        self.assertIn("setResourceStatus", self.crud)

    def test_controller_adopts_the_server_order(self):
        self.assertIn("const refresh = useCallback(", self.crud)
        self.assertIn("await refresh(resource)", self.crud)
        self.assertIn("reload: refresh", self.crud)


if __name__ == "__main__":
    unittest.main()
