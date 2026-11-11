from django.test import TestCase
from rest_framework.test import APIClient
from apps.course.models import Course
from apps.student.models import Student

from .models import Enrollment


class EnrollmentApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/enrollments/"
        self.course_1 = Course.objects.create(title='Sample title', description='Sample description content')
        self.student_1 = Student.objects.create(name='Sample name', email='Sample email')

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"course": self.course_1.pk, "student": self.student_1.pk, "status": 'active', "enrolled_at": "2024-01-01T00:00:00Z"}, format="json")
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
        self.assertIn("course", response.json())
        self.assertIn("student", response.json())

    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {"course": 999999, "student": self.student_1.pk, "status": 'active', "enrolled_at": "2024-01-01T00:00:00Z"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("course", invalid.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
