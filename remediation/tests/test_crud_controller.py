"""The generated CRUD controller owns record identity and state reconciliation.

F16: edit and delete reached the API but the list kept the old values, because
App.jsx compared a record object with an id. The controller now resolves the
canonical id, replaces the matching record from the server response and removes
only the deleted record. These tests pin that behaviour down without a browser.
"""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from agents.domain_validator import _check_crud_controller
from remediation.tests.support import SHOPPING_PLAN, build_project


class GeneratedCrudSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name)
        build_project(cls.root, SHOPPING_PLAN, backend=False, frontend=True)
        cls.src = cls.root / "frontend" / "src"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_controller_and_identity_modules_are_generated(self):
        self.assertTrue((self.src / "recordIdentity.js").is_file())
        self.assertTrue((self.src / "crud.js").is_file())
        identity = (self.src / "recordIdentity.js").read_text(encoding="utf-8")
        for helper in ("recordId", "sameRecord", "requireRecordId", "mergeRecord", "removeRecord"):
            with self.subTest(helper=helper):
                self.assertIn(f"export function {helper}", identity)

    def test_app_delegates_crud_to_the_controller(self):
        app = (self.src / "App.jsx").read_text(encoding="utf-8")
        self.assertIn('import { useResources } from "./crud.js";', app)
        self.assertIn("const { items, error, create, update, remove } = useResources(resources);", app)
        self.assertIn('onUpdate={(record, changes) => update("product", record, changes)}', app)
        self.assertIn('onDelete={(record) => remove("product", record)}', app)
        # The API helpers are only referenced in the resource map, never called.
        self.assertNotRegex(app, r"\b(?:update|delete)[A-Z]\w*\s*\(")

    def test_controller_never_compares_a_record_with_an_id(self):
        controller = (self.src / "crud.js").read_text(encoding="utf-8")
        self.assertIn("requireRecordId(recordOrId", controller)
        self.assertIn("mergeRecord(current[resource] || [], reconciled)", controller)
        self.assertIn("removeRecord(current[resource] || [], id)", controller)
        # A bare `entry.id === record` comparison is what broke the UI.
        self.assertNotRegex(controller, r"\.id\s*===\s*record\b")


class RecordIdentityRuntimeTests(unittest.TestCase):
    """The pure helpers are executed by Node, exactly as the browser would."""

    SCRIPT = """
import {
  mergeRecord,
  recordId,
  removeRecord,
  requireRecordId,
  sameRecord,
} from "./recordIdentity.js";

const results = {};
results.idNumber = recordId(7);
results.idString = recordId(" 7 ");
results.idRecord = recordId({ id: 7 });
results.idNestedRecord = recordId({ id: { id: 7 } });
results.idMissing = recordId({ name: "no id" });
results.idNull = recordId(null);
results.idEmpty = recordId("   ");
results.idBoolean = recordId({ id: true });
results.same = [sameRecord(7, "7"), sameRecord({ id: 7 }, 7), sameRecord(null, 7)];

const original = [
  { id: 1, name: "first", amount: "1.00" },
  { id: 2, name: "second", amount: "2.00" },
];
const updated = mergeRecord(original, { id: 2, name: "second edited" });
results.mergeNames = updated.map((entry) => entry.name);
results.mergeKeepsId = updated[1].id;
results.mergeKeepsSibling = updated[0].amount;
results.mergeServerWins = mergeRecord(original, { id: 2, name: "server", extra: 1 })[1];
results.mergeNoDuplicate = mergeRecord(original, { id: 1, name: "edited" }).length;
results.mergeUnknownRecord = mergeRecord(original, { id: 99, name: "ghost" }).length;
results.mergeInvalid = mergeRecord(original, { name: "no id" }).length;
results.mergeStringMatch = mergeRecord(original, { id: "2", name: "string id" })[1].name;

const removed = removeRecord(original, { id: 2 });
results.removeLength = removed.length;
results.removeRemaining = removed.map((entry) => entry.id);
results.removeStringId = removeRecord(original, "1").map((entry) => entry.id);
results.removeForeign = removeRecord(original, { id: 99 }).length;
results.removeInvalid = removeRecord(original, null).length;
results.removeKeepsOriginalArray = original.length;

let thrown = "";
try {
  requireRecordId({ name: "no id" }, "Update");
} catch (error) {
  thrown = error.message;
}
results.requireThrows = thrown;
results.requireAcceptsRecord = requireRecordId({ id: 5 }, "Update");
results.requireAcceptsString = requireRecordId(" 5 ", "Delete");

console.log(JSON.stringify(results));
"""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name)
        build_project(cls.root, SHOPPING_PLAN, backend=False, frontend=True)
        cls.harness = cls.root / "identity-check.mjs"
        cls.harness.write_text(cls.SCRIPT, encoding="utf-8")
        (cls.root / "package.json").write_text('{"type": "module"}', encoding="utf-8")
        shutil.copy(cls.root / "frontend" / "src" / "recordIdentity.js", cls.root / "recordIdentity.js")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_identity_and_reconciliation(self):
        result = subprocess.run(
            ["node", str(self.harness)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout.strip().splitlines()[-1])

        # A. ID normalisation
        self.assertEqual(data["idNumber"], 7)
        self.assertEqual(data["idString"], "7")
        self.assertEqual(data["idRecord"], 7)
        self.assertEqual(data["idNestedRecord"], 7)
        self.assertIsNone(data["idMissing"])
        self.assertIsNone(data["idNull"])
        self.assertIsNone(data["idEmpty"])
        self.assertIsNone(data["idBoolean"])
        self.assertEqual(data["same"], [True, True, False])

        # B. State reconciliation after a successful update
        self.assertEqual(data["mergeNames"], ["first", "second edited"])
        self.assertEqual(data["mergeKeepsId"], 2)
        self.assertEqual(data["mergeKeepsSibling"], "1.00")
        self.assertEqual(data["mergeServerWins"]["extra"], 1)
        self.assertEqual(data["mergeNoDuplicate"], 2)
        self.assertEqual(data["mergeUnknownRecord"], 2)
        self.assertEqual(data["mergeInvalid"], 2)
        self.assertEqual(data["mergeStringMatch"], "string id")

        # C. State reconciliation after a successful delete
        self.assertEqual(data["removeLength"], 1)
        self.assertEqual(data["removeRemaining"], [1])
        self.assertEqual(data["removeStringId"], [2])
        self.assertEqual(data["removeForeign"], 2)
        self.assertEqual(data["removeInvalid"], 2)
        self.assertEqual(data["removeKeepsOriginalArray"], 2)

        # D. A record without an id is reported, never used as a URL segment
        self.assertIn("needs a saved record", data["requireThrows"])
        self.assertEqual(data["requireAcceptsRecord"], 5)
        self.assertEqual(data["requireAcceptsString"], "5")


class CrudContractValidationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        build_project(self.root, SHOPPING_PLAN, backend=False, frontend=True)
        self.frontend = self.root / "frontend"

    def _errors(self):
        app = (self.frontend / "src" / "App.jsx").read_text(encoding="utf-8")
        errors = []
        _check_crud_controller(errors, self.frontend, app)
        return errors

    def test_generated_app_is_accepted(self):
        self.assertEqual(self._errors(), [])

    def test_app_that_calls_the_api_helpers_is_rejected(self):
        app = (self.frontend / "src" / "App.jsx").read_text(encoding="utf-8")
        broken = app.replace(
            'onDelete={(record) => remove("product", record)}',
            'onDelete={(record) => deleteProduct(record)}',
        )
        errors = []
        _check_crud_controller(errors, self.frontend, broken)
        self.assertTrue(any("calls the API client directly" in error for error in errors), errors)

    def test_app_without_the_controller_is_rejected(self):
        app = (self.frontend / "src" / "App.jsx").read_text(encoding="utf-8")
        broken = app.replace("useResources", "ownRecordsState").replace('"./crud.js"', '"./api.js"')
        errors = []
        _check_crud_controller(errors, self.frontend, broken)
        self.assertTrue(any("CRUD controller" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
