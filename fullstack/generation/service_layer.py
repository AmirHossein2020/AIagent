"""The generated service layer: authorization, workflows and transactional services.

Business rules live here, not in serializers or views. Every function has an
explicit operation id in its name, checks the compiled access model, applies the
server-side tenant/owner identity and runs inside ``transaction.atomic()`` when it
writes more than one thing (a transition re-checks its source state under a row
lock, so two concurrent callers cannot both win).

The three generated modules:

``common/authorization.py``  the compiled policy (modes, ownership, tenant);
``common/workflows.py``      the approved transitions, per resource;
``apps/<app>/services.py``   one function per approved operation.

Nothing here reads a request field for identity: the actor is the session user,
and an ownership/tenant value is always assigned from it.
"""

from fullstack.generation import api


def _lines(*parts):
    return "\n".join(part for part in parts if part is not None)


def authorization_module(generation_input):
    resources = {}
    models = {}
    for resource in generation_input.resources:
        resources[resource.name] = {
            "access": {
                "read": resource.access.read,
                "create": resource.access.create,
                "update": resource.access.update,
                "delete": resource.access.delete,
                "transition": resource.access.transition,
            },
            "owner_field": resource.owner_field,
            "tenant_field": resource.tenant_field,
        }
        models[resource.name] = (resource.app, api.model_name(resource))
    role_principals = {role.id: role.principal for role in generation_input.roles}

    return _lines(
        '"""Compiled access model: deny by default, identity always server-side."""',
        "",
        "from django.apps import apps",
        "",
        "from common.errors import NotAuthenticated, NotFound, PolicyDenied",
        "",
        "RESOURCES = " + _repr(resources, 1),
        "",
        "MODELS = " + _repr(models, 1),
        "",
        "ROLE_PRINCIPALS = " + _repr(role_principals, 1),
        "",
        "",
        "def model_for(resource):",
        '    app_label, model_name = MODELS[resource]',
        '    return apps.get_model(app_label, model_name)',
        "",
        "",
        "def require(actor, resource, verb, instance=None):",
        '    """The one object/collection permission check; raises a typed refusal."""',
        "    spec = RESOURCES[resource]",
        '    mode = spec["access"].get(verb, "none")',
        '    if mode == "none":',
        "        raise PolicyDenied(",
        '            f"{resource}.{verb} is not permitted by the access model.",',
        '            code="permission_denied",',
        "        )",
        '    if mode == "public":',
        '        if verb != "read":',
        '            raise PolicyDenied("public access is read-only.")',
        "        return",
        "    if not actor.is_authenticated:",
        '        raise NotAuthenticated("Authentication is required.")',
        '    if mode == "staff" and not actor.is_staff:',
        '        raise PolicyDenied("This operation requires staff.")',
        '    if mode == "owner" and instance is not None:',
        '        owner_field = spec["owner_field"]',
        "        if not owner_field or getattr(instance, owner_field) != actor.id:",
        '            raise NotFound("No such object for this caller.")',
        '    if instance is not None and spec["tenant_field"]:',
        '        tenant_field = spec["tenant_field"]',
        "        if actor.tenant_id is None or getattr(instance, tenant_field) != actor.tenant_id:",
        '            raise NotFound("No such object for this caller.")',
        "",
        "",
        "def visible_queryset(actor, resource, verb):",
        '    """Every collection is filtered before it is counted, never after."""',
        "    require(actor, resource, verb)",
        "    spec = RESOURCES[resource]",
        "    queryset = model_for(resource).objects.all()",
        '    if spec["tenant_field"]:',
        "        if not actor.is_authenticated or actor.tenant_id is None:",
        '            raise NotAuthenticated("A tenant identity is required.")',
        '        queryset = queryset.filter(**{spec["tenant_field"]: actor.tenant_id})',
        '    if spec["access"].get(verb) == "owner":',
        '        queryset = queryset.filter(**{spec["owner_field"]: actor.id})',
        "    return queryset",
        "",
        "",
        "def assign_identity(actor, resource, data):",
        '    """Server-side ownership: a client never names its own owner or tenant."""',
        "    spec = RESOURCES[resource]",
        "    values = dict(data)",
        '    if spec["owner_field"]:',
        '        values[spec["owner_field"]] = actor.id',
        '    if spec["tenant_field"]:',
        "        if actor.tenant_id is None:",
        '            raise NotAuthenticated("A tenant identity is required.")',
        '        values[spec["tenant_field"]] = actor.tenant_id',
        "    return values",
        "",
        "",
        "def require_principal(actor, role, resource, instance=None):",
        '    """A workflow actor is a declared role, resolved to a principal."""',
        "    principal = ROLE_PRINCIPALS.get(role)",
        "    if principal is None:",
        '        raise PolicyDenied("The workflow actor role is not declared.")',
        '    if principal == "staff":',
        "        if not actor.is_authenticated or not actor.is_staff:",
        '            raise PolicyDenied("This transition requires staff.")',
        "        return",
        '    if principal == "owner":',
        "        require(actor, resource, \"update\", instance)",
        "        return",
        '    if principal == "authenticated":',
        "        if not actor.is_authenticated:",
        '            raise NotAuthenticated("Authentication is required.")',
        "        return",
        '    if principal == "anonymous":',
        "        return",
        '    raise PolicyDenied("The workflow actor role is not usable.")',
        "",
    )


def _repr(value, indent=0):
    """A deterministic Python literal with stable key order."""
    pad = "    " * indent
    if isinstance(value, dict):
        if not value:
            return "{}"
        inner = ",\n".join(
            f"{pad}    {key!r}: {_repr(item, indent + 1)}" for key, item in sorted(value.items())
        )
        return "{\n" + inner + ",\n" + pad + "}"
    if isinstance(value, tuple):
        body = ", ".join(_repr(item, indent) for item in value)
        if len(value) == 1:
            body += ","
        return "(" + body + ")"
    if isinstance(value, list):
        return "[" + ", ".join(_repr(item, indent) for item in value) + "]"
    return repr(value)


def workflows_module(generation_input):
    workflows = {}
    for workflow in generation_input.workflows:
        transitions = {}
        for transition in workflow.transitions:
            transitions[transition.name] = {
                "workflow_id": workflow.id,
                "actor": workflow.actor_role,
                "principal": workflow.actor_principal,
                "source": transition.source,
                "target": transition.target,
                "irreversible": transition.irreversible,
            }
        workflows.setdefault(workflow.resource, {}).update(transitions)
    return _lines(
        '"""The approved workflow transitions, exactly as the contract declares them."""',
        "",
        "TRANSITIONS = " + _repr(workflows, 1),
        "",
        "STATUS_FIELD = \"status\"",
        "",
    )


def _test_value(field, index):
    if field.type in ("int", "decimal"):
        return str(index + 1)
    if field.type == "float":
        return str(index + 1) + ".5"
    if field.type == "bool":
        return "True"
    if field.type == "date":
        return "'2026-01-0" + str(min(index + 1, 9)) + "'"
    if field.type == "datetime":
        return "'2026-01-01T00:00:00Z'"
    return "'" + field.name.replace("_", " ").title() + " value'"


def _create_payload(resource, *, suffix=""):
    entries = []
    for index, field in enumerate(api.input_fields(resource)):
        value = _test_value(field, index)
        if suffix and field.type in ("str", "text"):
            value = value[:-1] + " " + suffix + "'"
        entries.append(f"{field.name!r}: {value}")
    for relation in api.relation_fields(resource):
        entries.append(f"{relation.name}_id!r: {{relation_id}}")
    return "{" + ", ".join(entries) + "}"


def services_module(generation_input, resource):
    workflow = next((item for item in generation_input.workflows if item.resource == resource.name), None)
    model = api.model_name(resource)
    name = resource.name
    lines = [
        '"""Transactional services for one resource; views contain no business logic."""',
        "",
        "from django.db import transaction",
        "",
        "from common import authorization",
        "from common.errors import Conflict, NotFound",
        "from common.workflows import STATUS_FIELD, TRANSITIONS",
        "",
        "from .models import " + model,
        "",
    ]
    if f"{name}.read" in resource.operations:
        lines += [
            "",
            f"def list_{name}(actor, *, page=1, page_size=25):",
            f'    """{name}.read (collection)."""',
            f'    queryset = authorization.visible_queryset(actor, "{name}", "read").order_by("id")',
            "    count = queryset.count()",
            "    start = (page - 1) * page_size",
            "    return count, list(queryset[start : start + page_size])",
            "",
            "",
            f"def get_{name}(actor, pk):",
            f'    """{name}.read (object)."""',
            f'    authorization.require(actor, "{name}", "read")',
            f'    instance = authorization.visible_queryset(actor, "{name}", "read").filter(pk=pk).first()',
            "    if instance is None:",
            '        raise NotFound("No such object for this caller.")',
            "    return instance",
        ]
    if f"{name}.create" in resource.operations:
        lines += [
            "",
            "",
            "@transaction.atomic",
            f"def create_{name}(actor, data):",
            f'    """{name}.create."""',
            f'    authorization.require(actor, "{name}", "create")',
            f'    values = authorization.assign_identity(actor, "{name}", data)',
        ]
        if resource.states and resource.initial:
            lines.append(f'    values.setdefault(STATUS_FIELD, "{resource.initial}")')
        lines += [
            f"    return {model}.objects.create(**values)",
        ]
    if f"{name}.update" in resource.operations:
        lines += [
            "",
            "",
            "@transaction.atomic",
            f"def update_{name}(actor, pk, data):",
            f'    """{name}.update."""',
            f'    instance = get_{name}(actor, pk)',
            f'    authorization.require(actor, "{name}", "update", instance)',
            "    for key, value in data.items():",
            "        setattr(instance, key, value)",
            "    instance.save()",
            "    return instance",
        ]
    if f"{name}.delete" in resource.operations:
        lines += [
            "",
            "",
            "@transaction.atomic",
            f"def delete_{name}(actor, pk):",
            f'    """{name}.delete."""',
            f'    instance = get_{name}(actor, pk)',
            f'    authorization.require(actor, "{name}", "delete", instance)',
            "    instance.delete()",
        ]
    if f"{name}.transition" in resource.operations and workflow is not None:
        lines += [
            "",
            "",
            "@transaction.atomic",
            f"def transition_{name}(actor, pk, transition):",
            f'    """{name}.transition: only the declared edges, re-checked under a row lock."""',
            f"    spec = TRANSITIONS.get(\"{name}\", {{}}).get(transition)",
            "    if spec is None:",
            '        raise NotFound("No such transition for this resource.")',
            f'    authorization.require(actor, "{name}", "transition")',
            f"    authorization.require_principal(actor, spec[\"actor\"], \"{name}\")",
            "    instance = (",
            f'        authorization.visible_queryset(actor, "{name}", "transition")',
            "        .select_for_update()",
            "        .filter(pk=pk)",
            "        .first()",
            "    )",
            "    if instance is None:",
            '        raise NotFound("No such object for this caller.")',
            "    current = getattr(instance, STATUS_FIELD)",
            '    if current != spec["source"]:',
            "        raise Conflict(",
            '            f"{transition} is not legal from {current!r}.",',
            '            code="invalid_transition",',
            '            details={"from": current, "expected": spec["source"]},',
            "        )",
            '    setattr(instance, STATUS_FIELD, spec["target"])',
            '    instance.save(update_fields=[STATUS_FIELD])',
            "    return instance",
        ]
    lines.append("")
    return "\n".join(lines) + "\n"


__all__ = ["authorization_module", "services_module", "workflows_module"]
