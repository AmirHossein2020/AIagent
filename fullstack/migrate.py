"""Deterministic migration from ``contract_version 1.0`` to ``1.1``.

The migration never widens a permission and never guesses a principal:

* ``access.write: "owner"`` becomes ``create`` + ``update`` for owners; ``delete``
  and ``transition`` stay ``none`` even though the 1.0 scalar nominally covered
  them.  Granting less is recoverable; granting delete is not.
* ``public_read`` becomes ``public`` on ``read`` only, and is refused anywhere else.
* A non-anonymous role becomes ``authenticated``; the owner must decide whether it
  is really ``staff`` or ``owner`` and approve again.
* ``ownership.kind: "tenant"`` with both fields present becomes ``tenant_owner``;
  a tenant without an owner stays ``tenant``.

Migration is a Draft-state action.  ``contract_version`` is part of the hashed
payload, so migrating changes ``payload_sha256`` and invalidates every approval.
That is intentional: an approval binds one exact document.
"""

import copy

from fullstack import access as access_module
from fullstack import contract as contract_module


class MigrationError(ValueError):
    """A document that cannot be migrated without guessing."""


def migrate_1_0_to_1_1(contract):
    """Return the 1.1 form of a 1.0 contract.  Pure and idempotent."""
    if not isinstance(contract, dict):
        raise MigrationError("the contract must be a JSON object")
    version = contract.get("contract_version")
    if version == "1.1":
        _reject_leftovers(contract)
        return copy.deepcopy(contract)
    if version != "1.0":
        raise MigrationError(f"unsupported contract_version {version!r}")

    migrated = copy.deepcopy(contract)
    for index, resource in enumerate(migrated.get("resources") or ()):
        if not isinstance(resource, dict):
            continue
        access = resource.get("access")
        if not isinstance(access, dict):
            raise MigrationError(
                f"resources[{index}] has no access block; an absent declaration cannot be migrated"
            )
        if "write" not in access:
            raise MigrationError(
                f"resources[{index}].access has no 'write' key; the 1.0 shape is not complete"
            )
        read = access.get("read")
        if read == "public_read":
            read = "public"
        write = access.get("write")
        if write == "public_read":
            raise MigrationError(
                f"resources[{index}].access.write is 'public_read'; a public write cannot be migrated"
            )
        resource["access"] = {
            "read": read,
            "create": write,
            "update": write,
            "delete": "none",
            "transition": "none",
        }
        ownership = resource.get("ownership")
        if isinstance(ownership, dict) and ownership.get("kind") == "tenant":
            if ownership.get("field") and ownership.get("tenant_field"):
                ownership["kind"] = "tenant_owner"

    for role in migrated.get("roles") or ():
        if not isinstance(role, dict):
            continue
        if role.get("principal") is not None:
            continue
        role["principal"] = "anonymous" if role.get("anonymous") else "authenticated"

    migrated["contract_version"] = "1.1"
    return migrated


def _reject_leftovers(contract):
    for index, resource in enumerate(contract.get("resources") or ()):
        if isinstance(resource, dict) and isinstance(resource.get("access"), dict):
            if "write" in resource["access"]:
                raise MigrationError(
                    f"resources[{index}].access still carries 'write'; a 1.1 document may not"
                )


def supported_versions():
    return tuple(contract_module.SUPPORTED_VERSIONS)


__all__ = ["MigrationError", "migrate_1_0_to_1_1", "supported_versions", "access_module"]
