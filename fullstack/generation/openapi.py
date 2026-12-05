"""OpenAPI 3.1, generated from the validated API projection and nothing else.

The document is not a second specification: every path, method, schema and
security requirement comes from :func:`fullstack.generation.api.build_endpoints`
and the frozen resource specs. :func:`validate_document` re-derives the endpoint
set and refuses a document that drifted from it, which is the only way the
generator can prove the file it ships describes the backend it emitted.
"""

import json

from fullstack.generation import api

OPENAPI_VERSION = "3.1.0"


def _ts_type(field_type):
    return {
        "str": "string",
        "text": "string",
        "int": "integer",
        "float": "number",
        "decimal": "number",
        "bool": "boolean",
        "date": "string",
        "datetime": "string",
    }.get(field_type, "string")


def _format(field_type):
    return {"date": "date", "datetime": "date-time", "decimal": "decimal"}.get(field_type)


def _property(name, field_type, read_only=False):
    entry = {"type": _ts_type(field_type)}
    format_ = _format(field_type)
    if format_:
        entry["format"] = format_
    if read_only:
        entry["readOnly"] = True
    return name, entry


def _resource_schema(resource):
    properties = {}
    required = []
    read_only = set()
    if resource.owner_field:
        read_only.add(resource.owner_field)
    if resource.tenant_field:
        read_only.add(resource.tenant_field)
    if resource.states:
        read_only.add("status")
    for field in api.visible_fields(resource):
        name, entry = _property(field.name, field.type, field.name in read_only)
        properties[name] = entry
        if field.required and field.name not in read_only:
            required.append(name)
    for relation in api.relation_fields(resource):
        name, entry = _property(relation.name + "_id", "int", relation.name in read_only)
        properties[name] = entry
    properties["id"] = {"type": "integer", "readOnly": True}
    return {
        "type": "object",
        "properties": dict(sorted(properties.items())),
        "required": sorted(required),
        "additionalProperties": False,
    }


def _input_schema(resource):
    properties = {}
    required = []
    for field in api.input_fields(resource):
        name, entry = _property(field.name, field.type)
        properties[name] = entry
        if field.required:
            required.append(name)
    for relation in api.relation_fields(resource):
        properties[relation.name + "_id"] = {"type": "integer"}
    return {
        "type": "object",
        "properties": dict(sorted(properties.items())),
        "required": sorted(required),
        "additionalProperties": False,
    }


def build_document(generation_input):
    endpoints = api.build_endpoints(generation_input)
    schemas = {}
    for resource in generation_input.resources:
        schemas[api.model_name(resource)] = _resource_schema(resource)
        schemas[api.input_model_name(resource)] = _input_schema(resource)
    schemas["Paginated"] = {
        "type": "object",
        "properties": {
            "count": {"type": "integer"},
            "results": {"type": "array", "items": {}},
        },
        "required": ["count", "results"],
    }
    schemas["Error"] = {
        "type": "object",
        "properties": {
            "error": {
                "type": "object",
                "properties": {
                    "code": {"type": "string"},
                    "message": {"type": "string"},
                    "details": {"type": "object"},
                },
                "required": ["code", "message"],
            }
        },
        "required": ["error"],
    }

    paths = {}
    for endpoint in endpoints:
        resource = generation_input.resource(endpoint.resource)
        entry = paths.setdefault(endpoint.path, {})
        method = endpoint.method.lower()
        if endpoint.verb == "transition":
            workflow = next(item for item in generation_input.workflows if item.resource == resource.name)
            transition = next(item for item in workflow.transitions if item.name == endpoint.transition)
            summary = f"{workflow.name}: {transition.name} ({transition.source} → {transition.target})"
            request_schema = None
            success = "200"
            body = None
        elif endpoint.verb == "read" and endpoint.collection:
            summary = f"List {resource.label}"
            request_schema = None
            success = "200"
            body = None
        elif endpoint.verb == "read":
            summary = f"Retrieve one {resource.label}"
            request_schema = None
            success = "200"
            body = None
        elif endpoint.verb == "create":
            summary = f"Create a {resource.label}"
            request_schema = api.input_model_name(resource)
            success = "201"
            body = None
        elif endpoint.verb == "update":
            summary = f"Update a {resource.label}"
            request_schema = api.input_model_name(resource)
            success = "200"
            body = None
        else:  # delete
            summary = f"Delete a {resource.label}"
            request_schema = None
            success = "204"
            body = None

        responses = {
            success: {
                "description": "Success",
                "content": (
                    {"application/json": {"schema": {"$ref": "#/components/schemas/" + api.model_name(resource)}}}
                    if endpoint.verb != "delete"
                    else {}
                ),
            },
            "400": {
                "description": "Validation error",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
            },
            "403": {
                "description": "Not authenticated or not permitted",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
            },
            "404": {
                "description": "Not found, or not visible to this caller",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
            },
        }
        if endpoint.verb == "transition":
            responses["409"] = {
                "description": "The transition is not legal from the current state",
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
            }
        operation = {
            "operationId": (
                f"{endpoint.resource}_{endpoint.verb}_{endpoint.transition}"
                if endpoint.transition
                else f"{endpoint.resource}_{endpoint.verb}"
                + ("_list" if endpoint.verb == "read" and endpoint.collection else "")
            ).rstrip("_"),
            "summary": summary,
            "tags": [resource.name],
            "security": [] if endpoint.public else [{"cookieAuth": []}],
            "responses": responses,
        }
        if request_schema:
            operation["requestBody"] = {
                "required": True,
                "content": {
                    "application/json": {"schema": {"$ref": "#/components/schemas/" + request_schema}}
                },
            }
        if endpoint.collection and endpoint.verb == "read":
            parameters = [
                {"name": "page", "in": "query", "schema": {"type": "integer", "minimum": 1}},
                {
                    "name": "page_size",
                    "in": "query",
                    "schema": {"type": "integer", "minimum": 1, "maximum": 100},
                },
            ]
            operation["parameters"] = parameters
        if "{pk}" in endpoint.path:
            operation.setdefault("parameters", []).append(
                {"name": "pk", "in": "path", "required": True, "schema": {"type": "integer"}}
            )
        entry[method] = operation

    return {
        "openapi": OPENAPI_VERSION,
        "info": {
            "title": generation_input.project.project_name or generation_input.project.django_project,
            "version": "1.0.0",
            "description": (
                "Generated from the sealed ApplicationContract "
                f"{generation_input.project.contract_id} ({generation_input.project.payload_sha256[:12]})."
            ),
        },
        "servers": [{"url": "/"}],
        "paths": dict(sorted(paths.items())),
        "components": {
            "schemas": dict(sorted(schemas.items())),
            "securitySchemes": {
                api.SESSION_SCHEME: {
                    "type": "apiKey",
                    "in": "cookie",
                    "name": "sessionid",
                    "description": "Django session authentication (CSRF enforced on unsafe methods).",
                }
            },
        },
    }


def dumps(document):
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def validate_document(document, generation_input):
    """``(issues)``: every discrepancy between a document and the API projection."""
    issues = []
    if document.get("openapi") != OPENAPI_VERSION:
        issues.append(f"openapi: expected {OPENAPI_VERSION}")
    expected = {}
    for endpoint in api.build_endpoints(generation_input):
        expected.setdefault(endpoint.path, set()).add(endpoint.method.lower())
    paths = document.get("paths") or {}
    if set(paths) != set(expected):
        issues.append(f"paths: expected {sorted(expected)}, found {sorted(paths)}")
    for path, methods in expected.items():
        found = {key for key in (paths.get(path) or {}) if key in ("get", "post", "patch", "delete")}
        if found != methods:
            issues.append(f"{path}: expected methods {sorted(methods)}, found {sorted(found)}")
    schemas = (document.get("components") or {}).get("schemas") or {}
    for resource in generation_input.resources:
        for name in (api.model_name(resource), api.input_model_name(resource)):
            if name not in schemas:
                issues.append(f"components.schemas: missing {name}")
    for path, methods in (paths or {}).items():
        for method, operation in methods.items():
            if method not in ("get", "post", "patch", "delete"):
                continue
            if not operation.get("operationId"):
                issues.append(f"{path}.{method}: missing operationId")
            for response in (operation.get("responses") or {}).values():
                for content in (response.get("content") or {}).values():
                    ref = ((content.get("schema") or {}).get("$ref") or "")
                    if ref and ref.rsplit("/", 1)[-1] not in schemas:
                        issues.append(f"{path}.{method}: unresolved schema ref {ref}")
    return tuple(issues)


__all__ = ["OPENAPI_VERSION", "build_document", "dumps", "validate_document"]
