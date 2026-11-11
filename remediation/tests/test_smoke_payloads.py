"""Type-aware smoke payloads (defect F3) and the repair guard."""

import datetime
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from remediation.tests.support import build_project

from core.orchestrator import Orchestrator
from core.smoke import FieldSpec, ProjectContract, _kind_for, load_contract

EXPENSE_PLAN = {
    "project_name": "Expenses",
    "project_type": "full_stack",
    "description": "Expense management application",
    "resources": [
        {
            "name": "expense",
            "fields": [
                {"name": "description", "type": "str", "required": True},
                {"name": "amount", "type": "decimal", "required": True},
                {"name": "spent_on", "type": "date", "required": True},
                {"name": "recorded_at", "type": "datetime", "required": True},
                {"name": "quantity", "type": "int", "required": True},
                {"name": "approved", "type": "bool", "default": False},
            ],
        }
    ],
}


class SmokePayloadTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="smoke_payload_"))
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)

    def test_field_kinds_are_type_specific(self):
        self.assertEqual(_kind_for("DateField"), "date")
        self.assertEqual(_kind_for("DateTimeField"), "datetime")
        self.assertEqual(_kind_for("TimeField"), "time")
        self.assertEqual(_kind_for("DecimalField"), "decimal")
        self.assertEqual(_kind_for("IntegerField"), "int")
        self.assertEqual(_kind_for("BooleanField"), "bool")

    def test_date_and_datetime_values_are_wire_correct(self):
        def value(kind):
            return ProjectContract._value(FieldSpec("x", kind), "m")

        self.assertEqual(value("date"), "2024-01-01")
        self.assertEqual(value("datetime"), "2024-01-01T00:00:00Z")
        self.assertEqual(value("time"), "12:00:00")
        self.assertEqual(value("decimal"), "7.50")
        self.assertEqual(value("int"), 7)
        self.assertIs(value("bool"), False)

        # Django accepts exactly these formats.
        datetime.date.fromisoformat(value("date"))
        datetime.datetime.fromisoformat(value("datetime").replace("Z", "+00:00"))
        datetime.time.fromisoformat(value("time"))

    def test_required_date_field_payload_uses_date_only(self):
        contract = ProjectContract(
            resource="expenses",
            app="expense",
            api_path="api/expenses",
            fields=[
                FieldSpec("description", "str", required=True),
                FieldSpec("amount", "decimal", required=True),
                FieldSpec("spent_on", "date", required=True),
                FieldSpec("recorded_at", "datetime", required=True),
            ],
        )
        payload = contract.payload("create")
        datetime.date.fromisoformat(payload["spent_on"])
        self.assertEqual(payload["spent_on"], "2024-01-01")
        self.assertEqual(payload["recorded_at"], "2024-01-01T00:00:00Z")

    def test_contract_reads_date_kind_from_generated_model(self):
        root = self.temp / "expense"
        build_project(root, EXPENSE_PLAN, frontend=False)
        contract = load_contract(root)
        kinds = {spec.name: spec.kind for spec in contract.fields}
        self.assertEqual(kinds["spent_on"], "date")
        self.assertEqual(kinds["recorded_at"], "datetime")
        self.assertEqual(kinds["amount"], "decimal")
        self.assertEqual(kinds["quantity"], "int")
        payload = contract.payload("create")
        datetime.date.fromisoformat(payload["spent_on"])

    def test_no_repair_for_a_4xx_on_a_smoke_payload(self):
        calls = []
        orchestrator = Orchestrator()
        orchestrator.fixer = SimpleNamespace(fix=lambda *args, **kwargs: calls.append(1) or {})
        failure = SimpleNamespace(
            repair_target="backend/apps/expense/views.py",
            last_error='[smoke] api create (expense): POST /api/expenses/ -> 400: {"spent_on":["Date has wrong format."]}',
            ok=False,
        )
        outcome = orchestrator._repair_runtime_failure(
            SimpleNamespace(root=Path(".")),
            SimpleNamespace(get_context=lambda *a, **k: "", update=lambda *a, **k: None),
            "Create an expense app",
            {"resource": "expense"},
            (),
            failure,
        )
        self.assertIsNone(outcome)
        self.assertEqual(calls, [], "the fixer must not patch app code for a rejected payload")


if __name__ == "__main__":
    unittest.main()
