"""Generated API tests: persistence, session auth, tenant isolation and workflow."""

from django.test import Client, TestCase

from apps.accounts.models import User

from .models import Customer


class CustomerApiTests(TestCase):
    tenant = 101
    other_tenant = 202

    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="pw-b234-strong", tenant_id=self.tenant)
        self.other = User.objects.create_user(username="other", password="pw-b234-strong", tenant_id=self.other_tenant)
        self.staff = User.objects.create_user(username="staff", password="pw-b234-strong", tenant_id=self.tenant, is_staff=True)
        self.client = Client()
        self.client.force_login(self.user)
        self._sequence = 0

    def next_value(self, label):
        self._sequence += 1
        return f"{label} {self._sequence}"

    def payload(self, **overrides):
        data = {"name": self.next_value("Name")}
        data.update(overrides)
        return data

    def related(self):
        values = {}
        return values

    def create_instance(self, user=None, tenant=None):
        values = dict(self.payload(), **self.related())
        values["owner"] = (user or self.user).id
        values["tenant"] = tenant if tenant is not None else self.tenant
        return Customer.objects.create(**values)

    def test_list_requires_authentication(self):
        response = Client().get("/api/customer/")
        self.assertIn(response.status_code, (401, 403))

    def test_list_is_scoped_to_the_callers_tenant(self):
        mine = self.create_instance()
        theirs = self.create_instance(user=self.other, tenant=self.other_tenant)
        response = self.client.get("/api/customer/")
        self.assertEqual(response.status_code, 200)
        ids = [row["id"] for row in response.json()["results"]]
        self.assertIn(mine.id, ids)
        self.assertNotIn(theirs.id, ids)

    def test_a_foreign_object_is_not_visible(self):
        theirs = self.create_instance(user=self.other, tenant=self.other_tenant)
        response = self.client.get(f"/api/customer/{theirs.id}/")
        self.assertEqual(response.status_code, 404)

    def test_create_persists_and_assigns_identity_server_side(self):
        data = dict(self.payload(), **self.related())
        data["owner"] = 9999
        data["tenant"] = 9999
        response = self.client.post("/api/customer/", data, content_type="application/json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Customer.objects.count(), 1)
        stored = Customer.objects.get()
        self.assertEqual(stored.owner, self.user.id)
        self.assertEqual(stored.tenant, self.tenant)

    def test_create_requires_csrf_when_csrf_is_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post("/api/customer/", {}, content_type="application/json")
        self.assertEqual(response.status_code, 403)

