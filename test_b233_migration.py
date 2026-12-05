"""B2.3.3 migration: 1.0 keeps its meaning, 1.1 never widens a permission."""

import copy
import unittest

from b233_fixtures import approval, dashboard, make_owner, resource
from fullstack import approvals, contract as C, migrate, results


def legacy_of(contract):
    """The same document as a 1.0 contract: two access keys, 1.0 version."""
    legacy = copy.deepcopy(contract)
    legacy["contract_version"] = "1.0"
    for item in legacy["resources"]:
        item["access"] = {"read": "none", "write": "none"}
    return legacy


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.plan, _, self.contract = dashboard()

    def test_a_1_0_document_migrates_to_five_verbs(self):
        migrated = migrate.migrate_1_0_to_1_1(legacy_of(self.contract))
        self.assertEqual(migrated["contract_version"], "1.1")
        for item in migrated["resources"]:
            self.assertEqual(
                sorted(item["access"]),
                ["create", "delete", "read", "transition", "update"],
            )

    def test_write_owner_becomes_create_and_update_only(self):
        legacy = legacy_of(self.contract)
        resource(legacy, "order")["access"]["write"] = "owner"
        migrated = migrate.migrate_1_0_to_1_1(legacy)
        access = resource(migrated, "order")["access"]
        self.assertEqual(access["create"], "owner")
        self.assertEqual(access["update"], "owner")
        self.assertEqual(access["delete"], "none")
        self.assertEqual(access["transition"], "none")

    def test_public_read_becomes_public(self):
        legacy = legacy_of(self.contract)
        resource(legacy, "order")["access"]["read"] = "public_read"
        migrated = migrate.migrate_1_0_to_1_1(legacy)
        self.assertEqual(resource(migrated, "order")["access"]["read"], "public")

    def test_tenant_ownership_with_both_fields_becomes_tenant_owner(self):
        legacy = legacy_of(self.contract)
        make_owner(legacy, kind="tenant", tenant_field="tenant")
        migrated = migrate.migrate_1_0_to_1_1(legacy)
        self.assertEqual(resource(migrated, "order")["ownership"]["kind"], "tenant_owner")

    def test_tenant_without_an_owner_field_stays_tenant(self):
        legacy = legacy_of(self.contract)
        item = resource(legacy, "order")
        item["fields"].append(
            {"name": "tenant", "type": "int", "required": False, "provenance": {"basis": "inferred", "confidence": 0.5}}
        )
        item["ownership"] = {"kind": "tenant", "field": "", "tenant_field": "tenant"}
        migrated = migrate.migrate_1_0_to_1_1(legacy)
        self.assertEqual(resource(migrated, "order")["ownership"]["kind"], "tenant")

    def test_roles_gain_a_principal_without_guessing_staff(self):
        legacy = legacy_of(self.contract)
        legacy["roles"] = [
            {"id": "guest", "name": "Guest", "anonymous": True, "grants": []},
            {"id": "customer", "name": "Customer", "anonymous": False, "grants": []},
        ]
        migrated = migrate.migrate_1_0_to_1_1(legacy)
        principals = {role["id"]: role["principal"] for role in migrated["roles"]}
        self.assertEqual(principals["guest"], "anonymous")
        self.assertEqual(principals["customer"], "authenticated")

    def test_migration_is_idempotent(self):
        once = migrate.migrate_1_0_to_1_1(legacy_of(self.contract))
        twice = migrate.migrate_1_0_to_1_1(once)
        self.assertEqual(C.payload_hash(once), C.payload_hash(twice))

    def test_a_1_1_document_with_a_write_key_is_refused(self):
        broken = copy.deepcopy(self.contract)
        resource(broken, "order")["access"]["write"] = "none"
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate_1_0_to_1_1(broken)

    def test_an_unsupported_version_is_refused(self):
        for version in ("0.9", "2.0", None):
            document = legacy_of(self.contract)
            document["contract_version"] = version
            with self.assertRaises(migrate.MigrationError):
                migrate.migrate_1_0_to_1_1(document)

    def test_an_absent_access_block_is_not_migrated(self):
        legacy = legacy_of(self.contract)
        del resource(legacy, "order")["access"]
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate_1_0_to_1_1(legacy)

    def test_a_public_write_is_not_migrated(self):
        legacy = legacy_of(self.contract)
        resource(legacy, "order")["access"]["write"] = "public_read"
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate_1_0_to_1_1(legacy)

    def test_migration_changes_the_payload_hash(self):
        legacy = legacy_of(self.contract)
        migrated = migrate.migrate_1_0_to_1_1(legacy)
        self.assertNotEqual(C.payload_hash(legacy), C.payload_hash(migrated))

    def test_migration_invalidates_an_existing_approval(self):
        legacy = legacy_of(self.contract)
        self.assertTrue(C.validate_contract(legacy).ok, C.validate_contract(legacy).issues)
        record = approval(legacy, "architecture")
        self.assertTrue(approvals.validate_approvals(legacy, [record]).result.ok)
        migrated = migrate.migrate_1_0_to_1_1(legacy)
        report = approvals.validate_approvals(migrated, [record])
        self.assertEqual(report.result.code, results.STALE_PLAN)

    def test_the_migrated_document_validates(self):
        migrated = migrate.migrate_1_0_to_1_1(legacy_of(self.contract))
        self.assertTrue(C.validate_contract(migrated).ok, C.validate_contract(migrated).issues)

    def test_the_1_0_document_still_validates(self):
        legacy = legacy_of(self.contract)
        self.assertTrue(C.validate_contract(legacy).ok, C.validate_contract(legacy).issues)


if __name__ == "__main__":
    unittest.main()
