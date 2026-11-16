from django.test import TestCase
from rest_framework.test import APIClient
from apps.project.models import Project

from .models import Task


class TaskApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/tasks/"
        self.project_1 = Project.objects.create(name='Sample name', description='Sample description content', status='planned')

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"title": 'Sample title', "description": 'Sample description content', "priority": 'low', "due_date": "2024-01-01", "project": self.project_1.pk}, format="json")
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
        self.assertIn("title", response.json())
        self.assertIn("priority", response.json())
        self.assertIn("due_date", response.json())
        self.assertIn("project", response.json())

    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {"title": 'Sample title', "description": 'Sample description content', "priority": 'low', "due_date": "2024-01-01", "project": 999999}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("project", invalid.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
