from django.test import TestCase
from rest_framework.test import APIClient
from apps.category.models import Category
from apps.customer.models import Customer
from apps.menu_item.models import MenuItem
from apps.order.models import Order

from .models import OrderItem


class OrderItemApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/order_items/"
        self.customer_1 = Customer.objects.create(name='Sample name', email='Sample email', phone='Sample phone')
        self.order_1 = Order.objects.create(customer=self.customer_1, status='pending')
        self.category_1 = Category.objects.create(name='Sample name', description='Sample description content')
        self.menu_item_1 = MenuItem.objects.create(name='Sample name', description='Sample description content', price="2.50", category=self.category_1)

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"order": self.order_1.pk, "menu_item": self.menu_item_1.pk, "quantity": 3, "unit_price": "2.50"}, format="json")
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
        self.assertIn("order", response.json())
        self.assertIn("menu_item", response.json())
        self.assertIn("quantity", response.json())
        self.assertIn("unit_price", response.json())

    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {"order": 999999, "menu_item": self.menu_item_1.pk, "quantity": 3, "unit_price": "2.50"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("order", invalid.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
