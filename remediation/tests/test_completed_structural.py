"""Structural detection of an unwanted Todo `completed` field (defect F2)."""

import shutil
import tempfile
import unittest
from pathlib import Path

from remediation.tests.support import ROOT, TODO_PLAN, build_project

from agents.domain_validator import validate_domain_conformance

APPOINTMENT_PLAN = {
    "project_name": "Booking",
    "project_type": "full_stack",
    "description": "Appointment booking application",
    "resources": [
        {"name": "customer", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "appointment",
            "fields": [
                {"name": "customer", "type": "fk", "related_to": "customer", "required": True},
                {"name": "starts_at", "type": "datetime", "required": True},
                {"name": "ends_at", "type": "datetime", "required": True},
                {
                    "name": "status",
                    "type": "str",
                    "required": True,
                    "choices": ["scheduled", "completed", "cancelled"],
                },
            ],
        },
    ],
}


class CompletedStructuralTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="completed_"))
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)

    def _project(self, plan, label):
        root = self.temp / label
        contract = build_project(root, plan)
        return root, contract

    def _errors(self, root, contract):
        return validate_domain_conformance(root, contract)

    def test_legitimate_completed_status_choice_is_accepted(self):
        root, contract = self._project(APPOINTMENT_PLAN, "booking")
        self.assertEqual(self._errors(root, contract), [])

    def test_completed_as_label_text_is_accepted(self):
        root, contract = self._project(APPOINTMENT_PLAN, "labels")
        item = root / "frontend" / "src" / "components" / "AppointmentItem.jsx"
        source = item.read_text(encoding="utf-8").replace(
            "<li className=\"item\">", "<li className=\"item\" title=\"Completed appointments\">"
        )
        item.write_text(source, encoding="utf-8")
        self.assertEqual(self._errors(root, contract), [])

    def test_completed_in_backend_comment_is_accepted(self):
        root, contract = self._project(APPOINTMENT_PLAN, "comment")
        models = root / "backend" / "apps" / "appointment" / "models.py"
        source = models.read_text(encoding="utf-8").replace(
            "class Appointment(models.Model):",
            "class Appointment(models.Model):\n    \"\"\"An appointment may be completed by staff.\"\"\"",
        )
        models.write_text(source, encoding="utf-8")
        self.assertEqual(self._errors(root, contract), [])

    def test_undeclared_model_field_is_rejected(self):
        root, contract = self._project(APPOINTMENT_PLAN, "model")
        models = root / "backend" / "apps" / "appointment" / "models.py"
        source = models.read_text(encoding="utf-8").replace(
            "    created_at = models.DateTimeField(auto_now_add=True)",
            "    completed = models.BooleanField(default=False)\n    created_at = models.DateTimeField(auto_now_add=True)",
        )
        models.write_text(source, encoding="utf-8")
        errors = self._errors(root, contract)
        self.assertTrue(any("completed" in error for error in errors), errors)
        self.assertTrue(any("declares the unrequested field" in error for error in errors), errors)

    def test_undeclared_serializer_field_is_rejected(self):
        root, contract = self._project(APPOINTMENT_PLAN, "serializer")
        serializers = root / "backend" / "apps" / "appointment" / "serializers.py"
        source = serializers.read_text(encoding="utf-8").replace(
            '"created_at"', '"completed", "created_at"'
        )
        serializers.write_text(source, encoding="utf-8")
        errors = self._errors(root, contract)
        self.assertTrue(any("serializers.py exposes" in error for error in errors), errors)

    def test_frontend_completed_identifier_is_rejected(self):
        root, contract = self._project(APPOINTMENT_PLAN, "frontend")
        item = root / "frontend" / "src" / "components" / "AppointmentItem.jsx"
        source = item.read_text(encoding="utf-8").replace(
            "<p className=\"item__title\">", "<p className=\"item__flag\">{String(item.completed)}</p>\n            <p className=\"item__title\">"
        )
        item.write_text(source, encoding="utf-8")
        errors = self._errors(root, contract)
        self.assertTrue(any("uses the unrequested field 'completed'" in error for error in errors), errors)

    def test_todo_project_may_declare_completed(self):
        root, contract = self._project(TODO_PLAN, "todo")
        self.assertIn("completed", {field.name for field in contract.resources[0].fields})
        self.assertEqual(self._errors(root, contract), [])

    def test_validator_no_longer_scans_whole_files_for_the_word(self):
        source = (ROOT / "agents" / "domain_validator.py").read_text(encoding="utf-8")
        self.assertNotIn('"completed" in haystack', source)
        self.assertNotIn("contains the unrequested field", source)
        self.assertIn("FIELD_IDENTIFIER_PATTERNS", source)


if __name__ == "__main__":
    unittest.main()
