"""B2.3.3 access model: validation and compiled policy (contract 1.1)."""

import copy
import unittest

from b233_fixtures import add_field, add_operation, add_role, add_workflow, dashboard, make_owner, resource, set_access
from fullstack import access, contract as C, results


def codes(report):
    return [issue["code"] for issue in report.issues]


class AccessValidationTests(unittest.TestCase):
    def setUp(self):
        self.plan, _, self.contract = dashboard()

    def report(self, contract=None, plan=None):
        return C.validate_contract(contract or self.contract, plan)

    def test_a_public_read_is_valid(self):
        set_access(self.contract, read="public")
        self.assertTrue(self.report().ok, self.report().issues)

    def test_public_create_is_refused(self):
        set_access(self.contract, create="public")
        report = self.report()
        self.assertEqual(report.code, results.SCHEMA_INVALID)
        self.assertIn("access.public_write", codes(report))

    def test_public_delete_and_transition_are_refused(self):
        for verb in ("delete", "transition"):
            contract = copy.deepcopy(self.contract)
            set_access(contract, **{verb: "public"})
            self.assertIn("access.public_write", codes(self.report(contract)), verb)

    def test_owner_access_without_ownership_is_refused(self):
        set_access(self.contract, update="owner")
        report = self.report()
        self.assertEqual(report.code, results.SCHEMA_INVALID)
        self.assertIn("access.owner_without_ownership", codes(report))

    def test_owner_access_with_user_ownership_is_valid(self):
        make_owner(self.contract, kind="owner")
        set_access(self.contract, update="owner", delete="owner")
        self.assertTrue(self.report().ok, self.report().issues)

    def test_tenant_owner_requires_both_fields(self):
        make_owner(self.contract, kind="tenant_owner", tenant_field="tenant")
        self.assertTrue(self.report().ok, self.report().issues)
        resource(self.contract, "order")["ownership"]["tenant_field"] = ""
        self.assertIn("ownership.required", codes(self.report()))

    def test_tenant_owner_with_declared_fields_is_valid(self):
        item = make_owner(self.contract, kind="tenant_owner", tenant_field="tenant")
        self.assertEqual(item["ownership"]["kind"], "tenant_owner")
        set_access(self.contract, read="owner", update="owner")
        self.assertTrue(self.report().ok, self.report().issues)

    def test_ownership_field_must_be_declared(self):
        item = resource(self.contract, "order")
        item["ownership"] = {"kind": "owner", "field": "ghost", "tenant_field": ""}
        self.assertIn("ownership.undeclared_field", codes(self.report()))

    def test_a_grant_may_not_exceed_the_access_model(self):
        add_role(self.contract, "staff", grants=[{"resource": "order", "operations": ["delete"], "scope": "all"}])
        report = self.report()
        self.assertEqual(report.code, results.SCHEMA_INVALID)
        self.assertIn("grant.exceeds_access", codes(report))

    def test_a_grant_inside_the_access_model_is_valid(self):
        set_access(self.contract, read="authenticated")
        add_role(self.contract, "staff", grants=[{"resource": "order", "operations": ["read"], "scope": "all"}])
        self.assertTrue(self.report().ok, self.report().issues)

    def test_scope_own_requires_ownership(self):
        set_access(self.contract, read="authenticated")
        add_role(self.contract, "customer", "owner", grants=[{"resource": "order", "operations": ["read"], "scope": "own"}])
        self.assertIn("grant.scope_ownership", codes(self.report()))

    def test_scope_own_with_ownership_is_valid(self):
        make_owner(self.contract, kind="owner")
        set_access(self.contract, read="owner")
        add_role(self.contract, "customer", "owner", grants=[{"resource": "order", "operations": ["read"], "scope": "own"}])
        self.assertTrue(self.report().ok, self.report().issues)

    def test_an_unknown_principal_is_refused(self):
        add_role(self.contract, "service", "service")
        self.assertIn("contract.enum", codes(self.report()))

    def test_anonymous_and_principal_must_agree(self):
        add_role(self.contract, "guest", "authenticated", anonymous=True)
        self.assertIn("role.principal_conflict", codes(self.report()))

    def test_a_workflow_actor_must_name_a_role(self):
        add_workflow(self.contract, actor="staff")
        self.contract["workflows"][0]["actor"] = "ghost"
        report = self.report()
        self.assertEqual(report.code, results.SCHEMA_INVALID)
        self.assertIn("workflow.actor_role", codes(report))

    def test_a_workflow_actor_naming_a_role_is_valid(self):
        add_workflow(self.contract, actor="staff")
        set_access(self.contract, transition="staff")
        self.assertTrue(self.report().ok, self.report().issues)

    def test_a_missing_verb_is_the_missing_access_model(self):
        del resource(self.contract, "order")["access"]["transition"]
        report = self.report()
        self.assertEqual(report.code, results.MISSING_ACCESS_MODEL)

    def test_the_legacy_write_key_is_refused_in_1_1(self):
        resource(self.contract, "order")["access"]["write"] = "authenticated"
        report = self.report()
        self.assertEqual(report.code, results.SCHEMA_INVALID)
        self.assertIn("access.write_removed", codes(report))

    def test_an_unknown_verb_is_refused(self):
        resource(self.contract, "order")["access"]["publish"] = "staff"
        self.assertIn("access.unknown_verb", codes(self.report()))

    def test_a_1_0_document_keeps_its_two_key_shape(self):
        legacy = copy.deepcopy(self.contract)
        legacy["contract_version"] = "1.0"
        for item in legacy["resources"]:
            item["access"] = {"read": "public_read", "write": "none"}
        self.assertTrue(C.validate_contract(legacy).ok, C.validate_contract(legacy).issues)

    def test_a_1_0_workflow_actor_is_not_checked_against_roles(self):
        legacy = copy.deepcopy(self.contract)
        legacy["contract_version"] = "1.0"
        for item in legacy["resources"]:
            item["access"] = {"read": "none", "write": "none"}
        legacy["roles"] = []
        legacy["workflows"] = [
            {
                "id": "wf.ship",
                "name": "ship",
                "resource": "order",
                "actor": "anyone",
                "trigger": "manual",
                "required_approval_types": [],
                "preconditions": [],
                "transitions": [],
                "invariants": [],
            }
        ]
        self.assertTrue(C.validate_contract(legacy).ok, C.validate_contract(legacy).issues)

    def test_a_1_1_shape_is_refused_under_version_1_0(self):
        legacy = copy.deepcopy(self.contract)
        legacy["contract_version"] = "1.0"
        report = C.validate_contract(legacy)
        self.assertEqual(report.code, results.MISSING_ACCESS_MODEL)
        self.assertIn("access.absent", codes(report))


class PolicyTests(unittest.TestCase):
    def policy(self, **modes):
        plan, _, contract = dashboard()
        item = resource(contract, "order")
        item["access"] = {
            "read": modes.get("read", "none"),
            "create": modes.get("create", "none"),
            "update": modes.get("update", "none"),
            "delete": modes.get("delete", "none"),
            "transition": modes.get("transition", "none"),
        }
        if modes.get("kind"):
            item["ownership"] = {
                "kind": modes["kind"],
                "field": modes.get("field", "owner"),
                "tenant_field": modes.get("tenant_field", ""),
            }
        return access.compile_policy(item)

    def test_public_read_allows_anonymous(self):
        self.assertTrue(self.policy(read="public").allows("read"))

    def test_authenticated_read_denies_anonymous(self):
        self.assertFalse(self.policy(read="authenticated").allows("read"))
        self.assertTrue(self.policy(read="authenticated").allows("read", authenticated=True))

    def test_owner_read_only_for_the_owner(self):
        policy = self.policy(read="owner", kind="owner")
        self.assertTrue(policy.allows("read", authenticated=True, is_owner=True))
        self.assertFalse(policy.allows("read", authenticated=True, is_owner=False))

    def test_update_never_implies_delete(self):
        policy = self.policy(update="owner", kind="owner")
        self.assertTrue(policy.allows("update", authenticated=True, is_owner=True))
        self.assertFalse(policy.allows("delete", authenticated=True, is_owner=True))

    def test_create_never_implies_update(self):
        policy = self.policy(create="authenticated")
        self.assertTrue(policy.allows("create", authenticated=True))
        self.assertFalse(policy.allows("update", authenticated=True))

    def test_delete_never_implies_transition(self):
        policy = self.policy(delete="staff", transition="none")
        self.assertTrue(policy.allows("delete", authenticated=True, staff=True))
        self.assertFalse(policy.allows("transition", authenticated=True, staff=True))

    def test_staff_mode_requires_staff(self):
        policy = self.policy(read="staff")
        self.assertFalse(policy.allows("read", authenticated=True))
        self.assertTrue(policy.allows("read", authenticated=True, staff=True))

    def test_scope_is_deny_by_default(self):
        policy = self.policy(read="none")
        self.assertEqual(policy.scope("read", authenticated=True), "none")

    def test_scope_public_is_all(self):
        self.assertEqual(self.policy(read="public").scope("read"), "all")

    def test_scope_authenticated(self):
        policy = self.policy(read="authenticated")
        self.assertEqual(policy.scope("read"), "none")
        self.assertEqual(policy.scope("read", authenticated=True), "all")

    def test_scope_owner_is_own(self):
        policy = self.policy(read="owner", kind="owner")
        self.assertEqual(policy.scope("read", authenticated=True, is_owner=True), "own")
        self.assertEqual(policy.scope("read", authenticated=True, is_owner=False), "none")

    def test_scope_staff_is_all_but_tenant_scoped(self):
        policy = self.policy(read="staff", kind="tenant_owner", tenant_field="tenant")
        self.assertEqual(policy.scope("read", authenticated=True, staff=True), "all")
        self.assertEqual(policy.tenant_filter(7), {"tenant": 7})

    def test_a_tenant_filter_is_applied_for_every_mode(self):
        for mode in ("public", "authenticated", "owner", "staff"):
            policy = self.policy(read=mode, kind="tenant_owner", tenant_field="tenant")
            self.assertEqual(policy.tenant_filter(3), {"tenant": 3}, mode)

    def test_no_tenant_field_means_no_tenant_filter(self):
        self.assertEqual(self.policy(read="public").tenant_filter(3), {})

    def test_compiling_never_grants_an_unknown_mode(self):
        plan, _, contract = dashboard()
        item = resource(contract, "order")
        item["access"] = {"read": "everyone"}
        self.assertEqual(access.compile_policy(item).allows("read"), False)


if __name__ == "__main__":
    unittest.main()
