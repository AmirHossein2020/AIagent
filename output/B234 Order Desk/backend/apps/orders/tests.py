"""Generated API tests: persistence, session auth, tenant isolation and workflow."""

from django.test import Client, TestCase

from apps.accounts.models import User

from .models import Order
from apps.customers.models import Customer


class OrderApiTests(TestCase):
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
        data = {"name": self.next_value("Name"), "quantity": 2, "note": self.next_value("Note")}
        data.update(overrides)
        return data

    def related(self):
        values = {}
        customer = Customer.objects.create(name=self.next_value("Name"), owner=self.user.id, tenant=self.tenant)
        values["customer_id"] = customer.id
        return values

    def create_instance(self, user=None, tenant=None):
        values = dict(self.payload(), **self.related())
        values["owner"] = (user or self.user).id
        values["tenant"] = tenant if tenant is not None else self.tenant
        return Order.objects.create(**values)

    def test_list_requires_authentication(self):
        response = Client().get("/api/order/")
        self.assertIn(response.status_code, (401, 403))

    def test_list_is_scoped_to_the_callers_tenant(self):
        mine = self.create_instance()
        theirs = self.create_instance(user=self.other, tenant=self.other_tenant)
        response = self.client.get("/api/order/")
        self.assertEqual(response.status_code, 200)
        ids = [row["id"] for row in response.json()["results"]]
        self.assertIn(mine.id, ids)
        self.assertNotIn(theirs.id, ids)

    def test_a_foreign_object_is_not_visible(self):
        theirs = self.create_instance(user=self.other, tenant=self.other_tenant)
        response = self.client.get(f"/api/order/{theirs.id}/")
        self.assertEqual(response.status_code, 404)

    def test_create_persists_and_assigns_identity_server_side(self):
        data = dict(self.payload(), **self.related())
        data["owner"] = 9999
        data["tenant"] = 9999
        response = self.client.post("/api/order/", data, content_type="application/json")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Order.objects.count(), 1)
        stored = Order.objects.get()
        self.assertEqual(stored.owner, self.user.id)
        self.assertEqual(stored.tenant, self.tenant)
        self.assertEqual(stored.status, "new")

    def test_a_relation_must_belong_to_the_callers_tenant(self):
        related = self.related()
        client = Client()
        client.force_login(self.other)
        data = dict(self.payload(), **related)
        response = client.post("/api/order/", data, content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_create_requires_csrf_when_csrf_is_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post("/api/order/", {}, content_type="application/json")
        self.assertEqual(response.status_code, 403)

    def test_update_is_permitted_by_the_access_model(self):
        instance = self.create_instance()
        response = self.client.patch(f"/api/order/{instance.id}/", {"name": "Updated"}, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        instance.refresh_from_db()
        self.assertEqual(instance.name, "Updated")

    def test_a_non_owner_cannot_update(self):
        instance = self.create_instance()
        client = Client()
        client.force_login(self.other)
        response = client.patch(f"/api/order/{instance.id}/", {}, content_type="application/json")
        self.assertEqual(response.status_code, 404)

    def test_a_declared_transition_moves_the_declared_edge(self):
        instance = self.create_instance()
        client = Client()
        client.force_login(self.staff)
        response = client.post(f"/api/order/{instance.id}/transitions/ship/")
        self.assertEqual(response.status_code, 200, response.content)
        instance.refresh_from_db()
        self.assertEqual(instance.status, "shipped")

    def test_an_illegal_transition_is_refused(self):
        instance = self.create_instance()
        Order.objects.filter(pk=instance.pk).update(status="shipped")
        client = Client()
        client.force_login(self.staff)
        response = client.post(f"/api/order/{instance.id}/transitions/ship/")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "invalid_transition")

    def test_an_unauthorized_actor_cannot_transition(self):
        instance = self.create_instance()
        client = Client()
        client.force_login(self.user)
        response = client.post(f"/api/order/{instance.id}/transitions/ship/")
        self.assertIn(response.status_code, (403, 404))

