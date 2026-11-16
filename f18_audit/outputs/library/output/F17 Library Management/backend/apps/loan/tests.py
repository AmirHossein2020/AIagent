from django.test import TestCase
from rest_framework.test import APIClient
from apps.author.models import Author
from apps.book.models import Book
from apps.member.models import Member

from .models import Loan


class LoanApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/loans/"
        self.author_1 = Author.objects.create(name='Sample name', bio='Sample bio content')
        self.book_1 = Book.objects.create(title='Sample title', isbn='Sample isbn', published_year=3)
        self.book_1.authors.set([self.author_1])
        self.member_1 = Member.objects.create(name='Sample name', email='Sample email', joined_on="2024-01-01")

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {"book": self.book_1.pk, "member": self.member_1.pk, "borrowed_at": "2024-01-01T00:00:00Z", "due_at": "2024-01-01T00:00:00Z", "returned_at": "2024-01-01T00:00:00Z"}, format="json")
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
        self.assertIn("book", response.json())
        self.assertIn("member", response.json())
        self.assertIn("borrowed_at", response.json())
        self.assertIn("due_at", response.json())

    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {"book": 999999, "member": self.member_1.pk, "borrowed_at": "2024-01-01T00:00:00Z", "due_at": "2024-01-01T00:00:00Z", "returned_at": "2024-01-01T00:00:00Z"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("book", invalid.json())

    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{self.list_url}999999/").status_code, 404)
