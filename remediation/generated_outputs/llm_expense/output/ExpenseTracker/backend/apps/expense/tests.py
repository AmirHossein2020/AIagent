from django.test import TestCase
from rest_framework.test import APIClient
from apps.category.models import Category
from apps.payment_method.models import PaymentMethod

from .models import Expense


class ExpenseApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/expenses/"
        self.category_1 = Category.objects.create(name='Sample name')
        self.payment_method_1 = PaymentMethod.objects.create(name='Sample name')

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"description": 'Sample description content', "amount": "2.50", "spent_date": "2024-01-01", "recorded_at": "2024-01-01T00:00:00Z", "category": self.category_1.pk, "payment_method": self.payment_method_1.pk}, format="json")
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
        self.assertIn("description", response.json())
        self.assertIn("amount", response.json())
        self.assertIn("spent_date", response.json())
        self.assertIn("recorded_at", response.json())
        self.assertIn("category", response.json())
        self.assertIn("payment_method", response.json())

    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {"description": 'Sample description content', "amount": "2.50", "spent_date": "2024-01-01", "recorded_at": "2024-01-01T00:00:00Z", "category": 999999, "payment_method": self.payment_method_1.pk}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("category", invalid.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
