"""Compiled access model: deny by default, identity always server-side."""

from django.apps import apps

from common.errors import NotAuthenticated, NotFound, PolicyDenied

RESOURCES = {
        'customer': {
            'access': {
                'create': 'authenticated',
                'delete': 'none',
                'read': 'authenticated',
                'transition': 'none',
                'update': 'none',
            },
            'owner_field': 'owner',
            'tenant_field': 'tenant',
        },
        'order': {
            'access': {
                'create': 'authenticated',
                'delete': 'none',
                'read': 'authenticated',
                'transition': 'staff',
                'update': 'owner',
            },
            'owner_field': 'owner',
            'tenant_field': 'tenant',
        },
    }

MODELS = {
        'customer': ('customers', 'Customer'),
        'order': ('orders', 'Order'),
    }

ROLE_PRINCIPALS = {
        'manager': 'staff',
    }


def model_for(resource):
    app_label, model_name = MODELS[resource]
    return apps.get_model(app_label, model_name)


def require(actor, resource, verb, instance=None):
    """The one object/collection permission check; raises a typed refusal."""
    spec = RESOURCES[resource]
    mode = spec["access"].get(verb, "none")
    if mode == "none":
        raise PolicyDenied(
            f"{resource}.{verb} is not permitted by the access model.",
            code="permission_denied",
        )
    if mode == "public":
        if verb != "read":
            raise PolicyDenied("public access is read-only.")
        return
    if not actor.is_authenticated:
        raise NotAuthenticated("Authentication is required.")
    if mode == "staff" and not actor.is_staff:
        raise PolicyDenied("This operation requires staff.")
    if mode == "owner" and instance is not None:
        owner_field = spec["owner_field"]
        if not owner_field or getattr(instance, owner_field) != actor.id:
            raise NotFound("No such object for this caller.")
    if instance is not None and spec["tenant_field"]:
        tenant_field = spec["tenant_field"]
        if actor.tenant_id is None or getattr(instance, tenant_field) != actor.tenant_id:
            raise NotFound("No such object for this caller.")


def visible_queryset(actor, resource, verb):
    """Every collection is filtered before it is counted, never after."""
    require(actor, resource, verb)
    spec = RESOURCES[resource]
    queryset = model_for(resource).objects.all()
    if spec["tenant_field"]:
        if not actor.is_authenticated or actor.tenant_id is None:
            raise NotAuthenticated("A tenant identity is required.")
        queryset = queryset.filter(**{spec["tenant_field"]: actor.tenant_id})
    if spec["access"].get(verb) == "owner":
        queryset = queryset.filter(**{spec["owner_field"]: actor.id})
    return queryset


def assign_identity(actor, resource, data):
    """Server-side ownership: a client never names its own owner or tenant."""
    spec = RESOURCES[resource]
    values = dict(data)
    if spec["owner_field"]:
        values[spec["owner_field"]] = actor.id
    if spec["tenant_field"]:
        if actor.tenant_id is None:
            raise NotAuthenticated("A tenant identity is required.")
        values[spec["tenant_field"]] = actor.tenant_id
    return values


def require_principal(actor, role, resource, instance=None):
    """A workflow actor is a declared role, resolved to a principal."""
    principal = ROLE_PRINCIPALS.get(role)
    if principal is None:
        raise PolicyDenied("The workflow actor role is not declared.")
    if principal == "staff":
        if not actor.is_authenticated or not actor.is_staff:
            raise PolicyDenied("This transition requires staff.")
        return
    if principal == "owner":
        require(actor, resource, "update", instance)
        return
    if principal == "authenticated":
        if not actor.is_authenticated:
            raise NotAuthenticated("Authentication is required.")
        return
    if principal == "anonymous":
        return
    raise PolicyDenied("The workflow actor role is not usable.")
