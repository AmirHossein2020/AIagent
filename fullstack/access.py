"""The access model of ``contract_version 1.1``: five verbs, four modes, no implication.

B2.3.2 could only *declare* that a resource was protected: one ``write`` scalar for
create, update, delete and transition alike.  This module holds the smallest model
that separates them, and the pure policy a generator must translate.

Three properties are load-bearing:

**A verb never implies another.**  ``update`` does not carry ``delete``, and
``delete`` does not carry ``transition``.  Each verb has its own mode, and a role
grant is valid only when it names a verb the resource itself allows.

**Deny by default.**  ``none`` is a declaration that permits nothing.  An absent
key is a defect, not an implicit ``none`` — ``_missing_access`` still has to see it
so ``blocked.missing_access_model`` can fire.

**Ownership is a property of the row, not of the request.**  ``owner`` requires a
declared ownership field; ``scope: "own"`` is meaningless without one; the tenant
filter is always applied, for every mode, from a server-side tenant identity.

Nothing here writes files, imports Django, or generates a route.  It is the policy
*value*; the generator that consumes it belongs to B2.3.4/B2.3.5.
"""

from dataclasses import dataclass, field

ACCESS_VERBS = ("read", "create", "update", "delete", "transition")
WRITE_VERBS = ("create", "update", "delete", "transition")
WRITE_VERB_SET = frozenset(WRITE_VERBS)

ACCESS_MODES = ("public", "authenticated", "owner", "staff", "none")
# The 1.0 spelling, kept only so a 1.0 document keeps its meaning.
ACCESS_MODES_10 = ("public_read", "authenticated", "owner", "staff", "none")

OWNERSHIP_KINDS = ("none", "owner", "tenant", "tenant_owner")
OWNERSHIP_KINDS_10 = ("none", "owner", "tenant")

PRINCIPALS = ("anonymous", "authenticated", "owner", "staff")
SCOPES = ("all", "own", "none")

# Modes that require row ownership to mean anything.
OWNED_MODES = frozenset({"owner"})


def modes_of(resource):
    """The resource's access block, or ``{}`` when it is absent or malformed."""
    access = (resource or {}).get("access")
    return access if isinstance(access, dict) else {}


def verbs_declared(resource):
    return [verb for verb in ACCESS_VERBS if verb in modes_of(resource)]


def effective_modes(resource):
    """Every declared verb's mode; absent verbs are simply absent."""
    access = modes_of(resource)
    return {verb: access[verb] for verb in ACCESS_VERBS if verb in access}


# ---------------------------------------------------------------- validation
def access_issues(resource, path, version):
    """``(path, code, message)`` for a 1.1 access block; empty when it is sound.

    1.0 keeps its own two-key shape and is not checked here.
    """
    issues = []
    access = modes_of(resource)
    if not access:
        return issues
    for key in sorted(access):
        if key == "write":
            issues.append(
                (
                    f"{path}.access.write",
                    "access.write_removed",
                    "contract_version 1.1 separates write access into create, update, delete and "
                    "transition; 'write' is not a 1.1 key",
                )
            )
        elif key not in ACCESS_VERBS:
            issues.append(
                (
                    f"{path}.access.{key}",
                    "access.unknown_verb",
                    f"{key!r} is not one of {', '.join(ACCESS_VERBS)}",
                )
            )
    for verb in ACCESS_VERBS:
        if verb not in access:
            continue
        mode = access[verb]
        if mode not in ACCESS_MODES:
            issues.append(
                (
                    f"{path}.access.{verb}",
                    "contract.enum",
                    f"access mode {mode!r} is unknown",
                )
            )
            continue
        if mode == "public" and verb != "read":
            issues.append(
                (
                    f"{path}.access.{verb}",
                    "access.public_write",
                    "public access is only legal for 'read': an unauthenticated write API must be "
                    "impossible by construction",
                )
            )
    ownership = (resource or {}).get("ownership") or {}
    kind = ownership.get("kind")
    if kind in ("owner", "tenant_owner") or access.get("update") in OWNED_MODES or access.get("delete") in OWNED_MODES:
        if kind not in ("owner", "tenant_owner"):
            for verb in ("update", "delete"):
                if access.get(verb) in OWNED_MODES:
                    issues.append(
                        (
                            f"{path}.access.{verb}",
                            "access.owner_without_ownership",
                            f"access.{verb} is 'owner' but the resource declares ownership.kind "
                            f"{kind!r}",
                        )
                    )
    return issues


def ownership_issues(resource, path, version):
    """``(path, code, message)`` for the 1.1 ownership block."""
    issues = []
    ownership = (resource or {}).get("ownership")
    if not isinstance(ownership, dict):
        return issues
    kind = ownership.get("kind")
    if kind not in OWNERSHIP_KINDS:
        return issues  # reported by the enum check
    field_names = {
        str(item.get("name"))
        for item in (resource or {}).get("fields") or ()
        if isinstance(item, dict)
    }
    owner_field = str(ownership.get("field") or "")
    tenant_field = str(ownership.get("tenant_field") or "")
    if kind in ("owner", "tenant_owner") and not owner_field:
        issues.append(
            (f"{path}.ownership.field", "ownership.required", "this ownership kind needs an owner field")
        )
    if kind in ("tenant", "tenant_owner") and not tenant_field:
        issues.append(
            (
                f"{path}.ownership.tenant_field",
                "ownership.required",
                "this ownership kind needs a tenant field",
            )
        )
    if kind == "none" and (owner_field or tenant_field):
        issues.append(
            (
                f"{path}.ownership",
                "contract.ownership",
                "ownership 'none' may not declare an owner or tenant field",
            )
        )
    for label, name in (("field", owner_field), ("tenant_field", tenant_field)):
        if name and name not in field_names:
            issues.append(
                (
                    f"{path}.ownership.{label}",
                    "ownership.undeclared_field",
                    f"{name!r} is not a declared field of this resource",
                )
            )
    return issues


def role_issues(contract, role, path, version):
    """Grant rules: a role may narrow the access model, never widen it."""
    issues = []
    principal = role.get("principal")
    if principal is not None and principal not in PRINCIPALS:
        issues.append(
            (
                f"{path}.principal",
                "contract.enum",
                f"principal {principal!r} is not one of {', '.join(PRINCIPALS)}",
            )
        )
    if principal is not None and isinstance(role.get("anonymous"), bool):
        expected = "anonymous" if role["anonymous"] else principal
        if role["anonymous"] and principal != "anonymous":
            issues.append(
                (
                    f"{path}.principal",
                    "role.principal_conflict",
                    "anonymous is true but principal is not 'anonymous'",
                )
            )
        elif not role["anonymous"] and principal == "anonymous":
            issues.append(
                (
                    f"{path}.principal",
                    "role.principal_conflict",
                    "anonymous is false but principal is 'anonymous'",
                )
            )
    resources = {
        str(item.get("name")): item
        for item in contract.get("resources") or ()
        if isinstance(item, dict) and item.get("name")
    }
    for position, grant in enumerate(role.get("grants") or ()):
        if not isinstance(grant, dict):
            continue
        grant_path = f"{path}.grants[{position}]"
        resource = resources.get(str(grant.get("resource") or ""))
        if resource is None:
            continue  # reference issue reported elsewhere
        # Only a verb the resource actually permits may be granted; a declared
        # 'none' is a declaration that permits nothing.
        allowed = {
            verb for verb, mode in effective_modes(resource).items() if mode != "none"
        }
        for operation in grant.get("operations") or ():
            if operation not in ACCESS_VERBS:
                continue  # enum issue reported elsewhere
            if operation not in allowed:
                issues.append(
                    (
                        f"{grant_path}.operations",
                        "grant.exceeds_access",
                        f"the grant names {operation!r} but the resource declares no "
                        f"access.{operation}",
                    )
                )
        if grant.get("scope") == "own":
            kind = (resource.get("ownership") or {}).get("kind")
            if kind not in ("owner", "tenant_owner"):
                issues.append(
                    (
                        f"{grant_path}.scope",
                        "grant.scope_ownership",
                        "scope 'own' needs row ownership; this resource has ownership.kind "
                        f"{kind!r}",
                    )
                )
    return issues


# --------------------------------------------------------------------- policy
@dataclass(frozen=True)
class ResourcePolicy:
    """The compiled access model of one resource.

    ``allows`` is the object-level answer; ``scope`` is the collection answer.
    Both are pure functions of the declaration plus the caller's server-derived
    identity — never of a request field.
    """

    resource: str
    access: dict = field(default_factory=dict)
    owner_field: str = ""
    tenant_field: str = ""

    def mode(self, verb):
        return self.access.get(verb, "none")

    def allows(self, verb, *, authenticated=False, staff=False, is_owner=False):
        mode = self.mode(verb)
        if mode == "none":
            return False
        if mode == "public":
            return verb == "read"
        if mode == "authenticated":
            return bool(authenticated)
        if mode == "owner":
            return bool(authenticated and is_owner)
        if mode == "staff":
            return bool(authenticated and staff)
        return False

    def scope(self, verb, *, authenticated=False, staff=False, is_owner=False):
        mode = self.mode(verb)
        if mode == "none":
            return "none"
        if mode == "public":
            return "all"
        if mode == "authenticated":
            return "all" if authenticated else "none"
        if mode == "owner":
            return "own" if (authenticated and is_owner) else "none"
        if mode == "staff":
            return "all" if (authenticated and staff) else "none"
        return "none"

    def tenant_filter(self, tenant):
        """The always-applied tenant predicate (empty when the resource has none)."""
        if not self.tenant_field:
            return {}
        return {self.tenant_field: tenant}


def compile_policy(resource):
    """A :class:`ResourcePolicy` from a validated resource declaration."""
    ownership = (resource or {}).get("ownership") or {}
    return ResourcePolicy(
        resource=str((resource or {}).get("name") or ""),
        access=dict(effective_modes(resource)),
        owner_field=str(ownership.get("field") or ""),
        tenant_field=str(ownership.get("tenant_field") or ""),
    )


def requires_ownership(resource):
    """True when any mode or grant refers to row ownership."""
    if any(mode in OWNED_MODES for mode in effective_modes(resource).values()):
        return True
    return (resource.get("ownership") or {}).get("kind") in ("owner", "tenant_owner")


__all__ = [
    "ACCESS_MODES",
    "ACCESS_MODES_10",
    "ACCESS_VERBS",
    "OWNERSHIP_KINDS",
    "OWNERSHIP_KINDS_10",
    "PRINCIPALS",
    "SCOPES",
    "ResourcePolicy",
    "WRITE_VERBS",
    "access_issues",
    "compile_policy",
    "effective_modes",
    "modes_of",
    "ownership_issues",
    "requires_ownership",
    "role_issues",
    "verbs_declared",
]
