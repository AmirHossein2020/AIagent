"""B2.3.4 generation tests: the gate, the artefacts and the safety properties.

These tests are fast on purpose. The *expensive* proof — generating a project and
running Django, its migrations and its own suite — lives in
``test_b234_acceptance.py``. Here the subject is the generator's decisions:
which operations may become endpoints, whether the four artefacts agree, and
whether a contract that is unapproved, unconfirmed, unsealed or 1.0 can enter at
all.
"""

import copy
import dataclasses
import json
import tempfile
import types
import unittest
from pathlib import Path

from b234_fixtures import approvals as fixture_approvals
from b234_fixtures import contract as fixture_contract
from b234_fixtures import evidence as fixture_evidence
from b234_fixtures import sealed_audit
from fullstack import contract as C
from fullstack import lifecycle
from fullstack import operations as O
from fullstack import results
from fullstack.generation import api, assemble, client, dry_run, frontend, openapi, prepare
from fullstack.generation import backend
from fullstack.generation.route import generate_for_decision, route_architecture


class GenerationTestCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="b234-unit-")
        self.root = Path(self.temporary.name)
        self.audit = sealed_audit(self.root / "audit")

    def tearDown(self):
        self.temporary.cleanup()

    def rewrite(self, mutate):
        """Re-seal a directory after mutating its contract, so only the intended
        defect remains. A mutation that the lifecycle rejects is still testable by
        calling the gate directly."""
        document = C.read_contract(self.audit)
        sealed = C.read_json(self.audit, C.SEALED_FILE)
        mutate(document, sealed)
        # Deliberately keep the *old* seal/approvals: that is what a tamper looks like.
        C.write_contract(self.audit, document)

    def prepare(self):
        return prepare(self.audit)

    def seal_copy(self, name, mutate):
        """A freshly sealed directory over a mutated contract, so only the intended
        generation-level defect remains for the gate to find."""
        document = copy.deepcopy(C.read_contract(self.audit))
        mutate(document)
        directory = self.root / name
        directory.mkdir()
        sidecar = fixture_evidence(document)
        C.write_contract(directory, document, C.hashes_of(document))
        O.write_evidence(directory, sidecar)
        for step in (
            lifecycle.validate(directory),
            lifecycle.render_preview(directory),
            lifecycle.record_approvals(directory, fixture_approvals(document, sidecar)),
            lifecycle.finalize(directory),
        ):
            self.assertTrue(step.ok, (name, step.to_dict()))
        return directory


class GateTests(GenerationTestCase):
    def test_a_sealed_contract_reaches_generation(self):
        prepared = self.prepare()
        self.assertTrue(prepared.ok, prepared.result.to_dict() if prepared.result else None)
        self.assertEqual(prepared.input.project.contract_id, "app-b234acceptance")
        self.assertEqual(
            prepared.input.operations(),
            (
                "customer.create",
                "customer.read",
                "order.create",
                "order.read",
                "order.transition",
                "order.update",
            ),
        )

    def test_the_input_is_immutable(self):
        generation_input = self.prepare().input
        with self.assertRaises(Exception):
            generation_input.resources = ()
        with self.assertRaises(Exception):
            generation_input.project.payload_sha256 = "0" * 64
        resource = generation_input.resource("order")
        self.assertIsInstance(resource.operations, frozenset)

    def test_dry_run_writes_nothing(self):
        before = sorted(path.name for path in self.audit.iterdir())
        result = dry_run(self.audit)
        self.assertTrue(result.ok, result.to_dict())
        self.assertEqual(before, sorted(path.name for path in self.audit.iterdir()))
        self.assertEqual(len(result.details["endpoints"]), 8)

    def test_an_unsealed_contract_is_refused(self):
        (self.audit / C.SEALED_FILE).unlink()
        prepared = self.prepare()
        self.assertFalse(prepared.ok)
        self.assertEqual(prepared.result.code, results.LIFECYCLE_INVALID)

    def test_a_contract_version_1_0_is_refused(self):
        self.rewrite(lambda contract, seal: contract.update({"contract_version": "1.0"}))
        prepared = self.prepare()
        self.assertFalse(prepared.ok)
        self.assertEqual(prepared.result.code, results.SCHEMA_INVALID)
        self.assertIn("generation.contract_version", {issue["code"] for issue in prepared.result.issues})

    def test_editing_the_payload_after_sealing_is_refused(self):
        document = C.read_contract(self.audit)
        document["resources"][1]["fields"][0]["required"] = False
        C.write_contract(self.audit, document)
        prepared = self.prepare()
        self.assertFalse(prepared.ok)
        self.assertIn(prepared.result.code, (results.STALE_PLAN, results.SCHEMA_CONFLICT))

    def test_removing_the_evidence_sidecar_is_refused(self):
        (self.audit / O.EVIDENCE_FILE).unlink()
        prepared = self.prepare()
        self.assertFalse(prepared.ok)
        self.assertEqual(prepared.result.code, results.STALE_PLAN)

    def test_removing_one_approval_after_sealing_is_refused(self):
        payload = C.read_json(self.audit, C.APPROVALS_FILE)
        payload["approvals"] = [item for item in payload["approvals"] if item["type"] != "workflow"]
        (self.audit / C.APPROVALS_FILE).write_text(json.dumps(payload), encoding="utf-8")
        prepared = self.prepare()
        self.assertFalse(prepared.ok)
        self.assertEqual(prepared.result.code, results.STALE_PLAN)

    def test_an_extra_operation_without_evidence_cannot_be_generated(self):
        """A write operation added to the payload invalidates the seal, and even a
        matching seal cannot make up for missing rung-3 evidence."""
        document = C.read_contract(self.audit)
        order = next(item for item in document["resources"] if item["name"] == "order")
        order["access"]["delete"] = "owner"
        order["capabilities"][0]["operation_ids"] = sorted(
            list(order["capabilities"][0]["operation_ids"]) + ["order.delete"]
        )
        C.write_contract(self.audit, document)
        prepared = self.prepare()
        self.assertFalse(prepared.ok)
        self.assertIn(prepared.result.code, (results.STALE_PLAN, results.SCHEMA_CONFLICT))

    def test_an_unsupported_effect_is_refused_at_the_gate(self):
        """Even with a fresh seal, a transition effect this phase cannot emit is a
        refusal rather than a generated no-op."""
        document = C.read_contract(self.audit)
        workflow = document["workflows"][0]
        workflow["transitions"][0]["effects"] = ["call_external_service"]
        contract = copy.deepcopy(document)
        # Rebuild the whole sealed directory from the mutated contract so the gate
        # sees a genuinely valid seal and has to refuse for the effect itself.
        directory = self.root / "effect"
        directory.mkdir()
        sidecar = fixture_evidence(contract)
        C.write_contract(directory, contract, C.hashes_of(contract))
        O.write_evidence(directory, sidecar)
        steps = (
            lifecycle.validate(directory),
            lifecycle.render_preview(directory),
            lifecycle.record_approvals(directory, fixture_approvals(contract, sidecar)),
            lifecycle.finalize(directory),
        )
        self.assertTrue(all(step.ok for step in steps), [step.to_dict() for step in steps])
        prepared = prepare(directory)
        self.assertFalse(prepared.ok)
        self.assertEqual(prepared.result.code, results.SCHEMA_CONFLICT)
        self.assertIn("generation.effect_unsupported", {issue["code"] for issue in prepared.result.issues})

    def test_declared_constraints_are_refused_not_dropped(self):
        def mutate(document):
            document["resources"][1]["constraints"] = [{"kind": "unique", "fields": ["name"]}]

        prepared = prepare(self.seal_copy("constraints", mutate))
        self.assertFalse(prepared.ok)
        self.assertIn(
            "generation.constraints_unsupported", {issue["code"] for issue in prepared.result.issues}
        )

    def test_a_transition_guard_is_refused_not_ignored(self):
        def mutate(document):
            document["workflows"][0]["transitions"][0]["guard"] = "quantity > 0"

        prepared = prepare(self.seal_copy("guard", mutate))
        self.assertFalse(prepared.ok)
        self.assertIn("generation.guard_unsupported", {issue["code"] for issue in prepared.result.issues})

    def test_a_workflow_precondition_is_refused_not_ignored(self):
        def mutate(document):
            document["workflows"][0]["preconditions"] = ["the order has stock"]

        prepared = prepare(self.seal_copy("precondition", mutate))
        self.assertFalse(prepared.ok)
        self.assertIn("generation.precondition_unsupported", {issue["code"] for issue in prepared.result.issues})

    def test_a_transition_without_a_status_field_is_refused(self):
        document = C.read_contract(self.audit)
        order = next(item for item in document["resources"] if item["name"] == "order")
        order["fields"] = [field for field in order["fields"] if field["name"] != "status"]
        directory = self.root / "nostatus"
        directory.mkdir()
        sidecar = fixture_evidence(document)
        C.write_contract(directory, document, C.hashes_of(document))
        O.write_evidence(directory, sidecar)
        for step in (
            lifecycle.validate(directory),
            lifecycle.render_preview(directory),
            lifecycle.record_approvals(directory, fixture_approvals(document, sidecar)),
            lifecycle.finalize(directory),
        ):
            self.assertTrue(step.ok, step.to_dict())
        prepared = prepare(directory)
        self.assertFalse(prepared.ok)
        codes = {issue["code"] for issue in prepared.result.issues}
        self.assertIn("generation.transition_field", codes)


class EndpointProjectionTests(GenerationTestCase):
    def setUp(self):
        super().setUp()
        self.input = self.prepare().input

    def test_only_declared_operations_become_endpoints(self):
        operations = {endpoint.operation_id for endpoint in api.build_endpoints(self.input)}
        self.assertEqual(operations, set(self.input.operations()))
        methods = {(endpoint.method, endpoint.path) for endpoint in api.build_endpoints(self.input)}
        self.assertIn(("POST", "/api/order/"), methods)
        self.assertIn(("PATCH", "/api/order/{pk}/"), methods)
        self.assertIn(("POST", "/api/order/{pk}/transitions/ship/"), methods)
        self.assertNotIn(("DELETE", "/api/order/{pk}/"), methods)
        self.assertNotIn(("PATCH", "/api/customer/{pk}/"), methods)

    def test_server_owned_fields_are_never_writable(self):
        order = self.input.resource("order")
        writable = {field.name for field in api.input_fields(order)}
        self.assertNotIn("status", writable)
        self.assertNotIn("owner", writable)
        self.assertNotIn("tenant", writable)
        self.assertIn("quantity", writable)

    def test_a_public_write_is_impossible_by_construction(self):
        for resource in self.input.resources:
            for verb in ("create", "update", "delete", "transition"):
                self.assertNotEqual(resource.access.mode(verb), "public")

    def test_the_openapi_document_matches_the_projection(self):
        document = openapi.build_document(self.input)
        self.assertEqual(openapi.validate_document(document, self.input), ())
        self.assertEqual(document["openapi"], "3.1.0")
        paths = document["paths"]
        self.assertIn("/api/order/", paths)
        self.assertIn("post", paths["/api/order/"])
        self.assertNotIn("delete", paths.get("/api/order/{pk}/", {}))
        order_schema = document["components"]["schemas"]["Order"]
        self.assertIn("readOnly", order_schema["properties"]["status"])
        self.assertNotIn("customer_id", document["components"]["schemas"]["OrderInput"]["required"])

    def test_openapi_validation_detects_a_missing_path(self):
        document = openapi.build_document(self.input)
        document["paths"].pop("/api/order/")
        issues = openapi.validate_document(document, self.input)
        self.assertTrue(any("paths" in issue for issue in issues))

    def test_the_typescript_client_covers_every_operation(self):
        source = client.build_client(self.input)
        for name in (
            "listOrder",
            "getOrder",
            "createOrder",
            "updateOrder",
            "transitionOrderShip",
            "listCustomer",
            "createCustomer",
        ):
            self.assertIn(name, source)
        self.assertEqual(source.count("fetch("), 1)
        self.assertIn('credentials: "include"', source)
        self.assertIn("X-CSRFToken", source)
        self.assertNotIn("deleteOrder", source)

    def test_the_frontend_shows_only_approved_actions(self):
        pages = frontend.frontend_files(self.input)
        order_page = pages["frontend/src/pages/OrderPage.tsx"]
        self.assertIn("createOrder", order_page)
        self.assertIn("updateOrder", order_page)
        self.assertIn("transitionOrderShip", order_page)
        self.assertNotIn("deleteOrder", order_page)
        customer_page = pages["frontend/src/pages/CustomerPage.tsx"]
        self.assertNotIn("updateCustomer", customer_page)
        for path, content in pages.items():
            if path.endswith(".tsx") and "/pages/" in path:
                self.assertNotIn("fetch(", content)
                self.assertNotIn("XMLHttpRequest", content)

    def test_the_backend_contains_no_unrestricted_viewset(self):
        files = backend.backend_files(self.input)
        views = files["backend/apps/orders/views.py"]
        self.assertNotIn("ModelViewSet", views)
        self.assertIn("class OrderList(APIView)", views)
        self.assertIn("class OrderShipTransition(APIView)", views)
        authorization = files["backend/common/authorization.py"]
        self.assertIn("visible_queryset", authorization)
        self.assertIn("assign_identity", authorization)
        self.assertNotIn("is_superuser", authorization)

    def test_the_backend_scopes_relation_querysets_to_the_caller(self):
        files = backend.backend_files(self.input)
        serializers = files["backend/apps/orders/serializers.py"]
        self.assertIn("def get_fields(self)", serializers)
        self.assertIn("tenant=tenant", serializers)
        self.assertIn("objects.none()", serializers)


class EmissionTests(GenerationTestCase):
    def setUp(self):
        super().setUp()
        self.input = self.prepare().input

    def test_generation_is_deterministic(self):
        first, _ = generate_files(self.input)
        second, _ = generate_files(self.input)
        self.assertEqual(sorted(first), sorted(second))
        for path in first:
            if path.startswith("backend/apps/") and path.endswith("migrations/__init__.py"):
                continue
            self.assertEqual(first[path], second[path], path)

    def test_structural_validation_catches_direct_fetch(self):
        files, _ = generate_files(self.input)
        tree = self.root / "tree"
        assemble.write_tree(tree, files)
        self.assertEqual(assemble.validate_it(self.input, tree), [])
        page = tree / "frontend/src/pages/OrderPage.tsx"
        page.write_text(page.read_text(encoding="utf-8") + '\nfetch("/api/order/");\n', encoding="utf-8")
        issues = assemble.validate_it(self.input, tree)
        self.assertTrue(any("calls the network directly" in issue for issue in issues), issues)

    def test_generated_tests_seed_only_the_user_columns_that_exist(self):
        # B2.4 scenario F: a single-owner project's generated suite called
        # create_user(tenant_id=...), so all four tests errored with TypeError
        # before running anything.
        tenant_files, _ = generate_files(self.input)
        tenant_tests = tenant_files["backend/apps/orders/tests.py"]
        self.assertIn("tenant_id=self.tenant", tenant_tests)

        single_owner = dataclasses.replace(
            self.input,
            resources=tuple(
                dataclasses.replace(resource, tenant_field="") for resource in self.input.resources
            ),
        )
        files, _ = generate_files(single_owner)
        tests = files["backend/apps/orders/tests.py"]
        self.assertNotIn("tenant_id", tests)
        self.assertIn('create_user(username="owner", password="pw-b234-strong")', tests)

    def test_generated_tests_act_as_a_principal_the_access_model_admits(self):
        # B2.4 scenario E: a staff-only surface's tests signed in as a non-staff
        # owner, so list and update answered 403 and the generated suite failed.
        files, _ = generate_files(self.input)
        self.assertIn("self.client.force_login(self.user)", files["backend/apps/orders/tests.py"])

        staff_only = dataclasses.replace(
            self.input,
            resources=tuple(
                dataclasses.replace(
                    resource,
                    access=dataclasses.replace(resource.access, read="staff", create="staff"),
                )
                for resource in self.input.resources
            ),
        )
        staff_files, _ = generate_files(staff_only)
        self.assertIn(
            "self.client.force_login(self.staff)", staff_files["backend/apps/orders/tests.py"]
        )

    def test_a_declared_constraint_violation_is_a_conflict_not_a_crash(self):
        # B2.4 scenarios C/D: a duplicate insert raised IntegrityError, which DRF
        # leaves unhandled, so the API answered 500 instead of a typed 409.
        files, _ = generate_files(self.input)
        errors = files["backend/common/errors.py"]
        self.assertIn("from django.db import IntegrityError", errors)
        self.assertIn("isinstance(exc, IntegrityError)", errors)
        self.assertIn("status=409", errors)

    def test_path_traversal_is_refused(self):
        with self.assertRaises(assemble.AssemblyError):
            assemble.write_tree(self.root / "tree", {"../escape.txt": "x"})
        with self.assertRaises(assemble.AssemblyError):
            assemble.write_tree(self.root / "tree", {"ok/../../escape.txt": "x"})

    def test_publication_never_overwrites(self):
        target = self.root / "published"
        target.mkdir()
        (target / "keep.txt").write_text("user work", encoding="utf-8")
        staged = self.root / ".staging" / "candidate"
        staged.mkdir(parents=True)
        (staged / "new.txt").write_text("new", encoding="utf-8")
        outcome = assemble.publish(staged, target, self.root)
        self.assertFalse(outcome.ok)
        self.assertTrue(outcome.conflict)
        self.assertEqual((target / "keep.txt").read_text(encoding="utf-8"), "user work")


def generate_files(generation_input):
    from fullstack.generation.generate import _build_files

    return _build_files(generation_input)


class RoutingTests(GenerationTestCase):
    def test_a_static_decision_is_not_routed_to_full_stack(self):
        result = route_architecture({"architecture": "static"})
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "refused.route_architecture_mismatch")

    def test_a_full_stack_decision_without_a_sealed_contract_is_blocked(self):
        result = generate_for_decision(
            {"architecture": "full_stack"}, self.root / "missing", self.root / "out"
        )
        self.assertFalse(result.ok)
        self.assertEqual(result.code, results.MISSING_APPROVED_SCHEMA)
        self.assertFalse((self.root / "out").exists())

    def test_a_full_stack_decision_with_a_sealed_contract_routes_to_generation(self):
        result = generate_for_decision(
            {"architecture": "full_stack"}, self.audit, self.root / "routed project"
        )
        self.assertTrue(result.ok, result.to_dict())
        self.assertTrue((self.root / "routed project" / "backend" / "manage.py").exists())


class ContractFixtureTests(unittest.TestCase):
    def test_the_fixture_itself_validates_and_seals(self):
        with tempfile.TemporaryDirectory(prefix="b234-fixture-") as temporary:
            audit = sealed_audit(Path(temporary) / "audit")
            document = C.read_contract(audit)
            sidecar = O.read_evidence(audit)
            self.assertTrue(C.validate_contract(document, evidence=sidecar).ok)
            self.assertEqual(lifecycle.derive_state(audit)[0], lifecycle.FINALIZATION)

    def test_the_fixture_declares_no_public_or_anonymous_access(self):
        document = fixture_contract()
        for resource in document["resources"]:
            for verb, mode in resource["access"].items():
                self.assertNotEqual(mode, "public")
            self.assertNotEqual(resource["ownership"]["kind"], "none")


class AccountsAdminTests(unittest.TestCase):
    """The user admin may only list columns the generated user model has."""

    @staticmethod
    def _input(tenant_field):
        return types.SimpleNamespace(resources=[types.SimpleNamespace(tenant_field=tenant_field)])

    def test_a_single_owner_project_does_not_list_a_missing_tenant_column(self):
        # B2.4 scenario F: UserAdmin listed tenant_id while the model omitted it,
        # so makemigrations failed with admin.E108 and nothing could be published.
        self.assertNotIn("tenant_id", backend.accounts_admin_module(self._input("")))
        self.assertNotIn("tenant_id", backend.accounts_models_module(self._input("")))

    def test_a_tenant_project_lists_the_tenant_column_it_declares(self):
        self.assertIn("tenant_id", backend.accounts_admin_module(self._input("tenant")))
        self.assertIn("tenant_id", backend.accounts_models_module(self._input("tenant")))


if __name__ == "__main__":
    unittest.main()
