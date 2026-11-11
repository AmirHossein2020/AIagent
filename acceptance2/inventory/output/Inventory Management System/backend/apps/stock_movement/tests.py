from django.test import TestCase
from rest_framework.test import APIClient
from apps.product.models import Product
from apps.supplier.models import Supplier

from .models import StockMovement


class StockMovementApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/stock_movements/"
        self.product_1 = Product.objects.create(sku='Sample sku', price="2.50", quantity=3)
        self.supplier_1 = Supplier.objects.create(name='Sample name', contact_info='Sample contact info content')

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"product": self.product_1.pk, "supplier": self.supplier_1.pk, "quantity": 3, "movement_type": 'in', "timestamp": "2024-01-01T00:00:00Z"}, format="json")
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
        self.assertIn("product", response.json())
        self.assertIn("supplier", response.json())
        self.assertIn("quantity", response.json())
        self.assertIn("movement_type", response.json())
        self.assertIn("timestamp", response.json())

    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {"product": 999999, "supplier": self.supplier_1.pk, "quantity": 3, "movement_type": 'in', "timestamp": "2024-01-01T00:00:00Z"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("product", invalid.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
