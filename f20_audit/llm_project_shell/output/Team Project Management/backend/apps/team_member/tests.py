from django.test import TestCase
from rest_framework.test import APIClient

from .models import TeamMember


class TeamMemberApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/team_members/"


    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"first_name": 'Sample first name', "last_name": 'Sample last name', "email": 'Sample email'}, format="json")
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
        self.assertIn("first_name", response.json())
        self.assertIn("last_name", response.json())
        self.assertIn("email", response.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
