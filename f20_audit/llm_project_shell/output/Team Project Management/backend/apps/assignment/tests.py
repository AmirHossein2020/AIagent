from django.test import TestCase
from rest_framework.test import APIClient
from apps.project.models import Project
from apps.task.models import Task
from apps.team_member.models import TeamMember

from .models import Assignment


class AssignmentApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/assignments/"
        self.project_1 = Project.objects.create(name='Sample name', description='Sample description content', status='planned')
        self.task_1 = Task.objects.create(title='Sample title', description='Sample description content', priority='low', due_date="2024-01-01", project=self.project_1)
        self.team_member_1 = TeamMember.objects.create(first_name='Sample first name', last_name='Sample last name', email='Sample email')

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"task": self.task_1.pk, "team_member": self.team_member_1.pk, "assigned_at": "2024-01-01T00:00:00Z"}, format="json")
        self.assertEqual(created.status_code, 201)
        record = created.json()
        detail_url = f"{self.list_url}{record['id']}/"
        self.assertEqual(self.client.get(detail_url).status_code, 200)
        self.assertEqual(len(self.client.get(self.list_url).json()), 1)
        self.assertEqual(self.client.delete(detail_url).status_code, 204)
        self.assertEqual(self.client.get(detail_url).status_code, 404)

    def test_required_fields_are_enforced(self):
        response = self.client.post(self.list_url, {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("task", response.json())
        self.assertIn("team_member", response.json())
        self.assertIn("assigned_at", response.json())

    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {"task": 999999, "team_member": self.team_member_1.pk, "assigned_at": "2024-01-01T00:00:00Z"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("task", invalid.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
