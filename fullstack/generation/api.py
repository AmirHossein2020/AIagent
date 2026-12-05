"""The single API projection every artefact is generated from.

Django routes, the OpenAPI document, the TypeScript client and the React
resource metadata must agree by construction, not by review. So they are all
built from :func:`build_endpoints`, which reads only the frozen
:class:`~fullstack.generation.input.GenerationInput` and produces one ordered
tuple of endpoints. If an operation is not in the contract it cannot appear in
any of the four artefacts, because it cannot appear here.

An endpoint exists only for a declared ``<resource>.<verb>`` operation. A model
alone generates a table and nothing else: no CRUD is implied by a resource.
"""

from dataclasses import dataclass

from fullstack.generation.input import SUPPORTED_FIELD_TYPES

SESSION_SCHEME = "cookieAuth"
SENSITIVE_LEVELS = ("sensitive",)
PRIVATE_LEVELS = ("pii", "sensitive")
WRITABLE_VERBS = ("create", "update")


@dataclass(frozen=True)
class Endpoint:
    operation_id: str
    resource: str
    verb: str
    method: str
    path: str
    collection: bool
    mode: str
    transition: str = ""

    @property
    def idempotent(self):
        return self.method in ("GET", "PATCH", "DELETE")

    @property
    def public(self):
        return self.mode == "public"


def _mode_for(access, verb):
    return access.mode(verb)


def build_endpoints(generation_input):
    """Every approved operation, in a deterministic contract-derived order."""
    endpoints = []
    for resource in generation_input.resources:
        base = f"/api/{resource.name}/"
        if f"{resource.name}.read" in resource.operations:
            endpoints.append(
                Endpoint(f"{resource.name}.read", resource.name, "read", "GET", base, True, _mode_for(resource.access, "read"))
            )
            endpoints.append(
                Endpoint(
                    f"{resource.name}.read",
                    resource.name,
                    "read",
                    "GET",
                    base + "{pk}/",
                    False,
                    _mode_for(resource.access, "read"),
                )
            )
        if f"{resource.name}.create" in resource.operations:
            endpoints.append(
                Endpoint(f"{resource.name}.create", resource.name, "create", "POST", base, True, _mode_for(resource.access, "create"))
            )
        if f"{resource.name}.update" in resource.operations:
            endpoints.append(
                Endpoint(
                    f"{resource.name}.update",
                    resource.name,
                    "update",
                    "PATCH",
                    base + "{pk}/",
                    False,
                    _mode_for(resource.access, "update"),
                )
            )
        if f"{resource.name}.delete" in resource.operations:
            endpoints.append(
                Endpoint(
                    f"{resource.name}.delete",
                    resource.name,
                    "delete",
                    "DELETE",
                    base + "{pk}/",
                    False,
                    _mode_for(resource.access, "delete"),
                )
            )
        if f"{resource.name}.transition" in resource.operations:
            for workflow in generation_input.workflows:
                if workflow.resource != resource.name:
                    continue
                for transition in workflow.transitions:
                    endpoints.append(
                        Endpoint(
                            f"{resource.name}.transition",
                            resource.name,
                            "transition",
                            "POST",
                            base + "{pk}/transitions/" + transition.name + "/",
                            False,
                            _mode_for(resource.access, "transition"),
                            transition=transition.name,
                        )
                    )
    return tuple(endpoints)


def endpoints_by_resource(generation_input):
    grouped = {}
    for endpoint in build_endpoints(generation_input):
        grouped.setdefault(endpoint.resource, []).append(endpoint)
    return grouped


def model_name(resource):
    """The PascalCase model/schema name, derived from the contract's model name."""
    parts = [part for part in str(resource.model).replace("-", "_").split("_") if part]
    return "".join(part[:1].upper() + part[1:] for part in parts) or "Resource"


def input_model_name(resource):
    return model_name(resource) + "Input"


def visible_fields(resource):
    """Fields an API response may carry; a 'sensitive' field never leaves the server."""
    return tuple(field for field in resource.fields if field.name not in resource.fields_for("sensitive"))


def input_fields(resource):
    """Fields a client may write, with server-owned fields removed."""
    server_owned = {"status"} if resource.states else set()
    if resource.owner_field:
        server_owned.add(resource.owner_field)
    if resource.tenant_field:
        server_owned.add(resource.tenant_field)
    return tuple(
        field
        for field in visible_fields(resource)
        if field.name not in server_owned and field.type in SUPPORTED_FIELD_TYPES
    )


def relation_fields(resource):
    """Relation fields exposed as ``<name>_id`` integers."""
    return tuple(relation for relation in resource.relations)


def response_fields(resource):
    """Field/schema pairs a response serializer and its TS interface share."""
    found = [(field.name, field.type, True) for field in visible_fields(resource)]
    for relation in relation_fields(resource):
        found.append((relation.name + "_id", "int", True))
    return tuple(found)


def writable_fields(resource):
    return tuple(field for field in input_fields(resource))


__all__ = [
    "Endpoint",
    "SESSION_SCHEME",
    "PRIVATE_LEVELS",
    "SENSITIVE_LEVELS",
    "WRITABLE_VERBS",
    "build_endpoints",
    "endpoints_by_resource",
    "input_fields",
    "input_model_name",
    "model_name",
    "relation_fields",
    "response_fields",
    "visible_fields",
    "writable_fields",
]
