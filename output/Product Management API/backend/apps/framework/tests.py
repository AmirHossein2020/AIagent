from django.test import TestCase
from rest_framework.test import APIClient

from .models import Framework


class FrameworkApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/framework/"

    def test_create_list_update_complete_delete(self):
        created = self.client.post(
            self.list_url,
            {"title": "Write tests", "description": "cover CRUD"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        payload = created.json()
        self.assertEqual(payload["title"], "Write tests")
        self.assertFalse(payload["completed"])
        detail_url = f"{self.list_url}{payload['id']}/"

        listed = self.client.get(self.list_url)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([item["id"] for item in listed.json()], [payload["id"]])

        updated = self.client.patch(detail_url, {"title": "Write more tests"}, format="json")
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["title"], "Write more tests")

        completed = self.client.patch(detail_url, {"completed": True}, format="json")
        self.assertEqual(completed.status_code, 200)
        self.assertTrue(completed.json()["completed"])

        deleted = self.client.delete(detail_url)
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(Framework.objects.count(), 0)

    def test_title_is_required_and_errors_are_field_scoped(self):
        response = self.client.post(self.list_url, {"description": "no title"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("title", response.json())

    def test_missing_item_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
