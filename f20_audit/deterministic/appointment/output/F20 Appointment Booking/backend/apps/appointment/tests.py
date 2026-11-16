from django.test import TestCase
from rest_framework.test import APIClient
from apps.customer.models import Customer
from apps.service.models import Service
from apps.staff_member.models import StaffMember

from .models import Appointment


class AppointmentApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/appointments/"
        self.customer_1 = Customer.objects.create(name='Sample name', email='Sample email', phone='Sample phone')
        self.service_1 = Service.objects.create(name='Sample name', duration_minutes=3, price="2.50")
        self.staff_member_1 = StaffMember.objects.create(name='Sample name', email='Sample email')

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"customer": self.customer_1.pk, "service": self.service_1.pk, "staff_member": self.staff_member_1.pk, "starts_at": "2024-01-01T00:00:00Z", "ends_at": "2024-01-01T00:00:00Z", "status": 'scheduled', "notes": 'Sample notes content'}, format="json")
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
        self.assertIn("customer", response.json())
        self.assertIn("service", response.json())
        self.assertIn("staff_member", response.json())
        self.assertIn("starts_at", response.json())
        self.assertIn("ends_at", response.json())

    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {"customer": 999999, "service": self.service_1.pk, "staff_member": self.staff_member_1.pk, "starts_at": "2024-01-01T00:00:00Z", "ends_at": "2024-01-01T00:00:00Z", "status": 'scheduled', "notes": 'Sample notes content'}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("customer", invalid.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
