"""The canonical ``ApplicationContract``: shape, payload hash and validation.

The contract is the single authoritative application specification. OpenAPI, the
TypeScript client and the Django backend are derived from it; nothing may be
derived from a second, competing description of the same application.

Three properties are load-bearing and were fixed by B2.3.0.1 (§D.2–§D.3):

**The payload is hashable by construction.** ``approvals``, ``hashes`` and ``api``
— and every key ending in ``_sha256`` — are removed before hashing. An approval
must name the hash of the document it approves and a hash cannot be one of its own
inputs, so both live beside the payload in sidecars, never inside it.

**The hash is canonical, not byte-based.** The payload is projected, key-sorted and
serialised with fixed separators (the same canonicalisation
:func:`site_pipeline.approval.plan_sha256` already applies to the plan), so
reformatting the file does not change its identity, while changing a single value
does. List order is preserved on purpose: ``resources[]`` order is part of the
document and the design does not make it irrelevant.

**Validation fails closed and never guesses.** Every key is required unless the
schema says otherwise, every vocabulary is closed, and an unknown key is a defect
rather than something to ignore.

Nothing in this module generates an application, writes a route, or decides an
access model: ``access`` is validated as a *declaration* (``none`` is a valid
declaration that permits nothing) and an absent declaration is the defect.
"""

import hashlib
import json
import re

from core.domain import NAME_RE, RESERVED_FIELD_NAMES, SCALAR_TYPES
from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED, BASIS_UNKNOWN, BASES
from site_pipeline.artifacts import assert_target

from fullstack import access as access_module
from fullstack import results as result_codes

CONTRACT_VERSION = "1.1"
# 1.0 documents keep their 1.0 meaning; nothing is reinterpreted implicitly.
SUPPORTED_VERSIONS = ("1.0", CONTRACT_VERSION)
CONTRACT_FILE = "app_contract.json"
HASHES_FILE = "app_contract.hashes.json"
APPROVALS_FILE = "app_contract.approvals.json"
REQUESTS_FILE = "approval_requests.json"
SEALED_FILE = "app_contract.sealed.json"

# Keys that may never appear inside the hashed payload, at any depth.
EXCLUDED_KEYS = frozenset({"approvals", "hashes", "api"})
EXCLUDED_SUFFIX = "_sha256"

HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")

APPLICATION_CLASSES = (1, 2, 3, 4, 5)
ARCHITECTURES = ("full_stack",)
SETTINGS_PROFILES = ("base", "dev", "prod")
ACCESS_MODES = access_module.ACCESS_MODES
ACCESS_MODES_10 = access_module.ACCESS_MODES_10
ACCESS_VERBS = access_module.ACCESS_VERBS
OWNERSHIP_KINDS = access_module.OWNERSHIP_KINDS
OWNERSHIP_KINDS_10 = access_module.OWNERSHIP_KINDS_10
PRINCIPALS = access_module.PRINCIPALS
SENSITIVITY_LEVELS = ("public", "internal", "pii", "sensitive")
ENTITY_STATES = ("observed", "strongly_inferred", "required_unspecified", "unknown")
CAPABILITY_CLASSES = (
    "observed",
    "strongly_inferred",
    "essential_product_requirement",
    "unknown_unsupported",
)
GRANT_SCOPES = ("all", "own", "none")
ENFORCED_BY = ("db_constraint", "service", "test")
RELATION_KINDS = ("fk", "m2m", "one_to_one")
ON_DELETE = ("CASCADE", "PROTECT", "SET_NULL", "DO_NOTHING")
OPERATION_VERBS = ("create", "read", "update", "delete", "transition")

# The closed effect vocabulary of §G.4: a transition may do these and nothing else.
# No transition carries arbitrary code, and a caller cannot add a tenth effect.
EFFECTS = (
    "create_record",
    "update_status",
    "snapshot_field",
    "increment_counter",
    "decrement_counter",
    "reserve_quantity",
    "release_quantity",
    "emit_notification",
    "call_external_service",
)

# The nine approval types of §I.1 and what each must bind to.
APPROVAL_TYPES = (
    "architecture",
    "schema",
    "ownership",
    "authentication",
    "sensitive_data",
    "workflow",
    "integration",
    "payment",
    "destructive",
)
SECTION_KEYS = ("schema_sha256", "workflow_sha256", "access_sha256", "integration_sha256")

TOP_LEVEL_KEYS = (
    "contract_version",
    "contract_id",
    "created_by_phase",
    "identity",
    "classification",
    "project",
    "resources",
    "workflows",
    "roles",
    "invariants",
    "provenance",
    "unknowns",
    "integration",
)

REQUIRED = {
    "identity": ("plan_id", "plan_sha256", "reconstruction_id", "project_name", "source_url", "origin"),
    "classification": ("class", "architecture", "basis", "evidence", "confidence"),
    "project": ("django_project", "apps", "settings_profile"),
    "resource": (
        "id",
        "name",
        "model",
        "app",
        "identity",
        "fields",
        "relations",
        "constraints",
        "lifecycle",
        "ownership",
        "access",
        "sensitivity",
        "capabilities",
        "provenance",
    ),
    "field": ("name", "type", "required", "provenance"),
    "relation": ("from", "to", "kind", "on_delete"),
    "lifecycle": ("status_states", "initial"),
    "ownership": ("kind", "field", "tenant_field"),
    "access": ("read", "write"),
    "capability": ("id", "classification", "assumption_id", "resources", "operation_ids"),
    "resource_provenance": ("entity_state", "evidence", "assumption_ids"),
    "field_provenance": ("basis",),
    "workflow": (
        "id",
        "name",
        "resource",
        "actor",
        "trigger",
        "required_approval_types",
        "preconditions",
        "transitions",
        "invariants",
    ),
    "transition": ("name", "from", "to", "guard", "effects", "idempotency", "irreversible", "defaulted"),
    "role": ("id", "name", "anonymous", "grants"),
    "grant": ("resource", "operations", "scope"),
    "invariant": ("id", "statement", "enforced_by"),
    "external_service": ("kind", "provider", "required_secrets"),
}

# Sections that may never appear inside the payload, per §D.2.
FORBIDDEN_PAYLOAD_KEYS = ("approvals", "hashes", "api")


# ------------------------------------------------------------------ payload
def strip_excluded(node):
    """The payload projection of ``node``: excluded keys removed at every level."""
    if isinstance(node, dict):
        return {
            key: strip_excluded(value)
            for key, value in node.items()
            if key not in EXCLUDED_KEYS and not str(key).endswith(EXCLUDED_SUFFIX)
        }
    if isinstance(node, list):
        return [strip_excluded(value) for value in node]
    return node


def canonical_text(payload):
    """The exact bytes a payload hash is taken over."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def payload_of(contract):
    """The contract's canonical payload (its hashable projection)."""
    return strip_excluded(contract)


def payload_hash(contract):
    """``payload_sha256``: the stable identity of the contract payload."""
    return hashlib.sha256(canonical_text(payload_of(contract)).encode("utf-8")).hexdigest()


def _hash_of(node):
    return hashlib.sha256(canonical_text(node).encode("utf-8")).hexdigest()


def _schema_projection(payload):
    """Resources with their fields, relations and constraints (§D.3).

    Access, ownership and sensitivity are projected out: they are their own
    section, so changing an access mode invalidates the access approval and leaves
    the schema approval intact exactly as §I.3 describes.
    """
    keys = ("id", "name", "model", "app", "identity", "fields", "relations", "constraints", "capabilities", "provenance")
    return {
        "resources": [
            {key: resource[key] for key in keys if key in resource}
            for resource in payload.get("resources") or ()
        ]
    }


def _workflow_projection(payload):
    return {
        "workflows": payload.get("workflows") or [],
        "invariants": payload.get("invariants") or [],
        "resources": [
            {"id": resource.get("id"), "name": resource.get("name"), "lifecycle": resource.get("lifecycle")}
            for resource in payload.get("resources") or ()
        ],
    }


def _access_projection(payload):
    keys = ("id", "name", "ownership", "access", "sensitivity")
    return {
        "roles": payload.get("roles") or [],
        "resources": [
            {key: resource[key] for key in keys if key in resource}
            for resource in payload.get("resources") or ()
        ],
    }


def _integration_projection(payload):
    return {"integration": payload.get("integration") or {}}


def section_hashes(contract):
    """The four section hashes, each computed from the same payload projection."""
    payload = payload_of(contract)
    return {
        "schema_sha256": _hash_of(_schema_projection(payload)),
        "workflow_sha256": _hash_of(_workflow_projection(payload)),
        "access_sha256": _hash_of(_access_projection(payload)),
        "integration_sha256": _hash_of(_integration_projection(payload)),
    }


def hashes_of(contract):
    """Everything ``app_contract.hashes.json`` records before generation.

    ``api_sha256`` is deliberately absent: it is the generated OpenAPI artefact's
    hash, written at generation time, and never an input to an approval.
    """
    payload = {
        "payload_sha256": payload_hash(contract),
        **section_hashes(contract),
    }
    identity = contract.get("identity") or {}
    plan_hash = str(identity.get("plan_sha256") or "")
    if plan_hash:
        payload["plan_sha256"] = plan_hash
    return payload


def contract_operations(contract):
    """Every confirmed operation id the payload declares, sorted.

    An operation exists in this contract only because a capability owns it (§D.2
    ``capabilities[].operation_ids[]``). Nothing derives an operation from a form,
    a button or a route: an operation not named here does not exist for the
    generator, and an approval naming it is rejected.
    """
    found = set()
    for resource in contract.get("resources") or ():
        if not isinstance(resource, dict):
            continue
        for capability in resource.get("capabilities") or ():
            if isinstance(capability, dict):
                found.update(str(item) for item in capability.get("operation_ids") or ())
    return sorted(found)


def operation_ids_by_resource(contract):
    found = {}
    for operation in contract_operations(contract):
        resource, _, verb = operation.partition(".")
        found.setdefault(resource, set()).add(verb)
    return {name: sorted(verbs) for name, verbs in sorted(found.items())}


def operation_subject(contract, operation_id, *, workflow=None):
    """Everything an operation's meaning depends on, as a canonical projection.

    Deliberately excludes ``capabilities``, ``roles`` and ``access``: declaring,
    authorising or approving an operation must not invalidate the evidence that
    justifies it — otherwise confirming an operation would invalidate its own
    record, the same circularity ``payload_sha256`` already avoids.  A changed
    plan, resource, field set, relation or transition edge does invalidate it.
    """
    resource_name, _, verb = str(operation_id).partition(".")
    resource = {}
    for candidate in contract.get("resources") or ():
        if isinstance(candidate, dict) and str(candidate.get("name")) == resource_name:
            resource = candidate
            break
    identity = contract.get("identity") or {}
    fields = [
        {
            "name": str(item.get("name")),
            "type": str(item.get("type")),
            "required": bool(item.get("required")),
        }
        for item in resource.get("fields") or ()
        if isinstance(item, dict)
    ]
    relations = [
        {"from": str(item.get("from")), "to": str(item.get("to")), "kind": str(item.get("kind"))}
        for item in resource.get("relations") or ()
        if isinstance(item, dict)
    ]
    edge = {"workflow_id": "", "transition": "", "from": "", "to": ""}
    if workflow:
        edge = {key: str(workflow.get(key) or "") for key in ("workflow_id", "transition", "from", "to")}
    ordered_fields = sorted(fields, key=lambda item: item["name"])
    return {
        "subject_version": "1.0",
        "observation_protocol_version": "1.0",
        "site": {
            "origin": str(identity.get("origin") or ""),
            "source_url": str(identity.get("source_url") or ""),
        },
        "plan": {
            "plan_id": str(identity.get("plan_id") or ""),
            "plan_sha256": str(identity.get("plan_sha256") or ""),
        },
        "resource": {
            "id": str(resource.get("id") or ""),
            "name": resource_name,
            "model": str(resource.get("model") or ""),
            "fields": ordered_fields,
            "relations": sorted(relations, key=lambda item: (item["from"], item["to"], item["kind"])),
        },
        "operation_id": str(operation_id),
        "verb": verb,
        "preconditions": {
            "ownership": str(((resource.get("ownership") or {}).get("kind")) or "none"),
            # D5a: the platform authentication is the Django session, for every verb.
            "authentication": "session",
        },
        "workflow": edge,
        "input_schema": ordered_fields,
    }


def subject_hash(subject):
    """``operation_subject_sha256``: the digest of an operation subject."""
    return _hash_of(subject)


# --------------------------------------------------------------- validation
def validate_contract(contract, plan=None, evidence=None):
    """Validate a contract on its own contents, and against ``plan`` when given.

    Returns a :class:`fullstack.results.ContractResult`. The *result* code is one
    of the reserved codes; individual issues carry finer codes and JSON paths.

    Order matters and is deterministic:

    1. structure and closed vocabularies → ``refused.schema_invalid``
    2. access declarations → ``blocked.missing_access_model``
    3. contradictions with the plan / evidence ladder → ``refused.schema_conflict``
    """
    issues = []
    if not isinstance(contract, dict):
        return result_codes.refused(
            result_codes.SCHEMA_INVALID, "the contract must be a JSON object", [result_codes.issue("$", "contract.type", "not an object")]
        )

    _check_top_level(contract, issues)
    if issues:
        return _invalid(issues)

    version = str(contract.get("contract_version"))
    _check_identity(contract, issues)
    _check_classification(contract, issues)
    _check_project(contract, issues)
    _check_resources(contract, issues, version)
    _check_workflows(contract, issues, version)
    _check_roles(contract, issues, version)
    _check_invariants(contract, issues)
    _check_provenance(contract, issues)
    _check_unknowns(contract, issues)
    _check_integration(contract, issues)
    _check_operations(contract, issues)

    for path in result_codes.api_sha256_forbidden_in_payload(contract):
        issues.append(
            result_codes.issue(
                path,
                "payload.api_hash",
                "api_sha256 belongs in the hashes sidecar: a payload that carries its own "
                "derived hash cannot be hashed",
            )
        )

    if issues:
        return _invalid(issues)

    missing_access, undeclared = _missing_access(contract, version)
    if missing_access:
        return result_codes.blocked(
            result_codes.MISSING_ACCESS_MODEL,
            "a resource declares no explicit access mode; an absent declaration is the "
            "defect, while 'none' is a valid declaration that permits nothing",
            missing_access,
            resources=undeclared,
        )

    conflicts = _conflicts_with_plan(contract, plan) if plan is not None else []
    conflicts.extend(_evidence_conflicts(contract, evidence))
    if conflicts:
        return result_codes.refused(
            result_codes.SCHEMA_CONFLICT,
            "the contract contradicts the plan or the confirmed evidence it claims to describe; "
            "a contract may narrow the plan, never widen it, and a write operation exists only "
            "when it was observed to work",
            conflicts,
        )

    return result_codes.ok(
        "the contract is valid",
        contract_id=str(contract.get("contract_id") or ""),
        payload_sha256=payload_hash(contract),
        section_hashes=section_hashes(contract),
    )


def _invalid(issues):
    return result_codes.refused(
        result_codes.SCHEMA_INVALID,
        "the contract does not validate",
        issues,
    )


def _require(obj, keys, path, kind, issues):
    for key in keys:
        if key not in obj:
            issues.append(result_codes.issue(f"{path}.{key}", f"contract.missing_{kind}", f"'{key}' is required"))


def _unknown_keys(obj, allowed, path, issues):
    for key in sorted(obj):
        if key not in allowed:
            issues.append(
                result_codes.issue(f"{path}.{key}", "contract.unknown_key", f"'{key}' is not part of the contract schema")
            )


def _check_hash(value, path, issues):
    text = str(value or "")
    if not HASH_PATTERN.match(text):
        issues.append(
            result_codes.issue(path, "contract.hash_format", "a hash must be 64 lowercase hex characters")
        )


def _check_top_level(contract, issues):
    for key in TOP_LEVEL_KEYS:
        if key not in contract:
            issues.append(result_codes.issue(f"$.{key}", "contract.missing_key", f"'{key}' is required"))
    for key in FORBIDDEN_PAYLOAD_KEYS:
        if key in contract:
            issues.append(
                result_codes.issue(
                    f"$.{key}",
                    "contract.payload_key",
                    f"'{key}' belongs in a sidecar; the hashed payload must exclude it",
                )
            )
    _unknown_keys(
        contract,
        set(TOP_LEVEL_KEYS) | {"contract_version", "contract_id", "created_by_phase"},
        "$",
        issues,
    )
    version = contract.get("contract_version")
    if version not in SUPPORTED_VERSIONS:
        issues.append(
            result_codes.issue(
                "$.contract_version",
                "contract.version",
                f"unsupported contract_version {version!r}; supported: {', '.join(SUPPORTED_VERSIONS)}",
            )
        )
    for key in ("contract_id", "created_by_phase"):
        if not str(contract.get(key) or "").strip():
            issues.append(result_codes.issue(f"$.{key}", "contract.empty", f"'{key}' must be stated"))


def _check_identity(contract, issues):
    identity = contract.get("identity") or {}
    if not isinstance(identity, dict):
        issues.append(result_codes.issue("$.identity", "contract.type", "identity must be an object"))
        return
    _require(identity, REQUIRED["identity"], "$.identity", "key", issues)
    _check_hash(identity.get("plan_sha256"), "$.identity.plan_sha256", issues)
    for key in ("plan_id", "reconstruction_id", "project_name", "source_url", "origin"):
        if key in identity and not isinstance(identity[key], str):
            issues.append(result_codes.issue(f"$.identity.{key}", "contract.type", "must be a string"))


def _check_classification(contract, issues):
    block = contract.get("classification") or {}
    if not isinstance(block, dict):
        issues.append(result_codes.issue("$.classification", "contract.type", "classification must be an object"))
        return
    _require(block, REQUIRED["classification"], "$.classification", "key", issues)
    if block.get("class") not in APPLICATION_CLASSES:
        issues.append(
            result_codes.issue("$.classification.class", "contract.enum", f"class {block.get('class')!r} is outside 1..5")
        )
    architecture = block.get("architecture")
    if architecture is not None and architecture not in ARCHITECTURES:
        issues.append(
            result_codes.issue(
                "$.classification.architecture", "contract.enum", f"architecture {architecture!r} is not full_stack"
            )
        )
    if block.get("basis") not in BASES:
        issues.append(result_codes.issue("$.classification.basis", "contract.enum", f"unknown basis {block.get('basis')!r}"))
    evidence = block.get("evidence")
    if not isinstance(evidence, list):
        issues.append(result_codes.issue("$.classification.evidence", "contract.type", "evidence must be a list"))
    elif block.get("basis") == BASIS_OBSERVED and not evidence:
        issues.append(
            result_codes.issue("$.classification.evidence", "contract.evidence", "an observed classification needs evidence")
        )
    confidence = block.get("confidence")
    if not isinstance(confidence, (int, float)) or not 0.0 <= float(confidence) <= 1.0:
        issues.append(result_codes.issue("$.classification.confidence", "contract.range", "confidence must be within 0..1"))


def _check_project(contract, issues):
    project = contract.get("project") or {}
    if not isinstance(project, dict):
        issues.append(result_codes.issue("$.project", "contract.type", "project must be an object"))
        return
    _require(project, REQUIRED["project"], "$.project", "key", issues)
    if not str(project.get("django_project") or "").strip():
        issues.append(result_codes.issue("$.project.django_project", "contract.empty", "the Django project name is required"))
    apps = project.get("apps")
    if not isinstance(apps, list) or not apps or not all(isinstance(item, str) and NAME_RE.match(item) for item in apps):
        issues.append(
            result_codes.issue("$.project.apps", "contract.apps", "apps must be a non-empty list of snake_case app names")
        )
    profile = project.get("settings_profile")
    if profile is not None and profile not in SETTINGS_PROFILES:
        issues.append(
            result_codes.issue("$.project.settings_profile", "contract.enum", f"settings_profile {profile!r} is unknown")
        )


def _check_resources(contract, issues, version=CONTRACT_VERSION):
    resources = contract.get("resources")
    if not isinstance(resources, list):
        issues.append(result_codes.issue("$.resources", "contract.type", "resources must be a list"))
        return
    seen_ids, seen_names = set(), set()
    for index, resource in enumerate(resources):
        path = f"$.resources[{index}]"
        if not isinstance(resource, dict):
            issues.append(result_codes.issue(path, "contract.type", "a resource must be an object"))
            continue
        _require(resource, REQUIRED["resource"], path, "key", issues)
        _unknown_keys(resource, set(REQUIRED["resource"]), path, issues)
        resource_id = str(resource.get("id") or "")
        name = str(resource.get("name") or "")
        if not resource_id:
            issues.append(result_codes.issue(f"{path}.id", "contract.empty", "a resource needs an id"))
        elif resource_id in seen_ids:
            issues.append(result_codes.issue(f"{path}.id", "contract.duplicate", f"resource id {resource_id!r} is declared twice"))
        else:
            seen_ids.add(resource_id)
        if not NAME_RE.match(name):
            issues.append(result_codes.issue(f"{path}.name", "contract.name", f"{name!r} is not a snake_case resource name"))
        elif name in seen_names:
            issues.append(result_codes.issue(f"{path}.name", "contract.duplicate", f"resource {name!r} is declared twice"))
        else:
            seen_names.add(name)
        for key in ("model", "app"):
            value = str(resource.get(key) or "")
            if not value:
                issues.append(result_codes.issue(f"{path}.{key}", "contract.empty", f"{key} is required"))
            elif not NAME_RE.match(value):
                issues.append(result_codes.issue(f"{path}.{key}", "contract.name", f"{value!r} is not a usable name"))
        if "identity" in resource and not isinstance(resource["identity"], dict):
            issues.append(result_codes.issue(f"{path}.identity", "contract.type", "identity must be an object"))
        _check_fields(resource, path, issues)
        _check_relations(resource, path, issues)
        _check_lifecycle(resource, path, issues)
        _check_ownership(resource, path, issues, version)
        _check_access_keys(resource, path, issues, version)
        _check_sensitivity(resource, path, issues)
        _check_capabilities(resource, path, issues)
        _check_resource_provenance(resource, path, issues)


def _check_fields(resource, path, issues):
    fields = resource.get("fields")
    if not isinstance(fields, list) or not fields:
        issues.append(result_codes.issue(f"{path}.fields", "contract.fields", "a resource needs at least one field"))
        return
    names = set()
    for index, field in enumerate(fields):
        field_path = f"{path}.fields[{index}]"
        if not isinstance(field, dict):
            issues.append(result_codes.issue(field_path, "contract.type", "a field must be an object"))
            continue
        _require(field, REQUIRED["field"], field_path, "key", issues)
        name = str(field.get("name") or "")
        if not NAME_RE.match(name) or name in RESERVED_FIELD_NAMES:
            issues.append(result_codes.issue(f"{field_path}.name", "contract.field_name", f"{name!r} is not a usable field name"))
        elif name in names:
            issues.append(result_codes.issue(f"{field_path}.name", "contract.duplicate", f"field {name!r} is declared twice"))
        else:
            names.add(name)
        field_type = str(field.get("type") or "")
        if field_type not in SCALAR_TYPES:
            issues.append(
                result_codes.issue(
                    f"{field_path}.type",
                    "contract.field_type",
                    f"type {field_type!r} is not one of the supported field types",
                )
            )
        if not isinstance(field.get("required"), bool):
            issues.append(result_codes.issue(f"{field_path}.required", "contract.type", "required must be a boolean"))
        provenance = field.get("provenance")
        if not isinstance(provenance, dict):
            issues.append(result_codes.issue(f"{field_path}.provenance", "contract.type", "a field needs provenance"))
            continue
        _require(provenance, REQUIRED["field_provenance"], f"{field_path}.provenance", "key", issues)
        basis = provenance.get("basis")
        if basis not in BASES:
            issues.append(
                result_codes.issue(f"{field_path}.provenance.basis", "contract.enum", f"unknown basis {basis!r}")
            )
        elif basis == BASIS_OBSERVED and not provenance.get("evidence"):
            issues.append(
                result_codes.issue(
                    f"{field_path}.provenance.evidence",
                    "contract.evidence",
                    "an observed field must cite the evidence that recorded it",
                )
            )
        elif basis == BASIS_UNKNOWN:
            issues.append(
                result_codes.issue(
                    f"{field_path}.provenance.basis",
                    "contract.field_unknown",
                    "a field whose provenance is unknown may not be generated as a column",
                )
            )
        if basis == BASIS_INFERRED:
            confidence = provenance.get("confidence")
            if confidence is None or not isinstance(confidence, (int, float)) or not 0.0 <= float(confidence) <= 1.0:
                issues.append(
                    result_codes.issue(
                        f"{field_path}.provenance.confidence",
                        "contract.range",
                        "an inferred field must state a confidence within 0..1",
                    )
                )


def _check_relations(resource, path, issues):
    relations = resource.get("relations")
    if not isinstance(relations, list):
        issues.append(result_codes.issue(f"{path}.relations", "contract.type", "relations must be a list"))
        return
    for index, relation in enumerate(relations):
        relation_path = f"{path}.relations[{index}]"
        if not isinstance(relation, dict):
            issues.append(result_codes.issue(relation_path, "contract.type", "a relation must be an object"))
            continue
        _require(relation, REQUIRED["relation"], relation_path, "key", issues)
        if relation.get("kind") not in RELATION_KINDS:
            issues.append(result_codes.issue(f"{relation_path}.kind", "contract.enum", f"kind {relation.get('kind')!r} is unknown"))
        if str(relation.get("on_delete") or "") not in ON_DELETE:
            issues.append(
                result_codes.issue(f"{relation_path}.on_delete", "contract.enum", f"on_delete {relation.get('on_delete')!r} is unknown")
            )
        for key in ("from", "to"):
            value = str(relation.get(key) or "")
            if not NAME_RE.match(value):
                issues.append(result_codes.issue(f"{relation_path}.{key}", "contract.name", f"{value!r} is not a resource name"))


def _check_lifecycle(resource, path, issues):
    lifecycle = resource.get("lifecycle")
    if not isinstance(lifecycle, dict):
        issues.append(result_codes.issue(f"{path}.lifecycle", "contract.type", "lifecycle must be an object"))
        return
    _require(lifecycle, REQUIRED["lifecycle"], f"{path}.lifecycle", "key", issues)
    states = lifecycle.get("status_states")
    if not isinstance(states, list) or not all(isinstance(item, str) and item.strip() for item in states):
        issues.append(
            result_codes.issue(f"{path}.lifecycle.status_states", "contract.type", "status_states must be a list of names")
        )
        return
    if len(set(states)) != len(states):
        issues.append(result_codes.issue(f"{path}.lifecycle.status_states", "contract.duplicate", "a status is declared twice"))
    initial = lifecycle.get("initial")
    if states and initial not in states:
        issues.append(
            result_codes.issue(
                f"{path}.lifecycle.initial", "contract.initial", "initial must be one of the declared status states"
            )
        )
    if not states and initial:
        issues.append(
            result_codes.issue(f"{path}.lifecycle.initial", "contract.initial", "an initial state needs at least one state")
        )


def _check_ownership(resource, path, issues, version=CONTRACT_VERSION):
    ownership = resource.get("ownership")
    if not isinstance(ownership, dict):
        issues.append(result_codes.issue(f"{path}.ownership", "contract.type", "ownership must be an object"))
        return
    _require(ownership, REQUIRED["ownership"], f"{path}.ownership", "key", issues)
    kind = ownership.get("kind")
    kinds = OWNERSHIP_KINDS_10 if version == "1.0" else OWNERSHIP_KINDS
    if kind not in kinds:
        issues.append(result_codes.issue(f"{path}.ownership.kind", "contract.enum", f"ownership kind {kind!r} is unknown"))
        return
    if version == "1.0":
        if kind in ("owner", "tenant") and not NAME_RE.match(str(ownership.get("field") or "")):
            issues.append(
                result_codes.issue(f"{path}.ownership.field", "contract.field_name", "an owned resource must name its owner field")
            )
        if kind == "tenant" and not NAME_RE.match(str(ownership.get("tenant_field") or "")):
            issues.append(
                result_codes.issue(f"{path}.ownership.tenant_field", "contract.field_name", "a tenant resource must name its tenant field")
            )
        if kind == "none" and (ownership.get("field") or ownership.get("tenant_field")):
            issues.append(
                result_codes.issue(
                    f"{path}.ownership", "contract.ownership", "ownership 'none' may not declare an owner or tenant field"
                )
            )
        return
    if kind in ("owner", "tenant_owner") and not NAME_RE.match(str(ownership.get("field") or "")):
        issues.append(
            result_codes.issue(f"{path}.ownership.field", "contract.field_name", "an owned resource must name its owner field")
        )
    if kind in ("tenant", "tenant_owner") and not NAME_RE.match(str(ownership.get("tenant_field") or "")):
        issues.append(
            result_codes.issue(f"{path}.ownership.tenant_field", "contract.field_name", "a tenant resource must name its tenant field")
        )
    for problem, code, message in access_module.ownership_issues(resource, path, version):
        issues.append(result_codes.issue(problem, code, message))


def _check_access_keys(resource, path, issues, version=CONTRACT_VERSION):
    """Structural check only; an *absent* access block is reported separately."""
    access = resource.get("access")
    if access is None:
        return
    if not isinstance(access, dict):
        issues.append(result_codes.issue(f"{path}.access", "contract.type", "access must be an object"))
        return
    if version == "1.0":
        for mode in ("read", "write"):
            if mode in access and access[mode] not in ACCESS_MODES_10:
                issues.append(
                    result_codes.issue(f"{path}.access.{mode}", "contract.enum", f"access mode {access[mode]!r} is unknown")
                )
        return
    for problem, code, message in access_module.access_issues(resource, path, version):
        issues.append(result_codes.issue(problem, code, message))


def _missing_access(contract, version=CONTRACT_VERSION):
    """Issues for resources without an explicit read/write declaration.

    Returns ``(issues, resource_names)``. Only a *missing* key counts: an access
    block that says ``none`` declares that nothing is permitted, which is exactly
    the fail-closed default the design asks for.
    """
    found = []
    names = set()
    required = ("read", "write") if version == "1.0" else ACCESS_VERBS
    for index, resource in enumerate(contract.get("resources") or ()):
        if not isinstance(resource, dict):
            continue
        access = resource.get("access")
        path = f"$.resources[{index}].access"
        name = str(resource.get("name") or resource.get("id") or f"resources[{index}]")
        if not isinstance(access, dict):
            names.add(name)
            found.append(
                result_codes.issue(
                    path,
                    "access.absent",
                    "the resource declares no access block; 'none' is a declaration, an absent key is the defect",
                )
            )
            continue
        for mode in required:
            if mode not in access:
                names.add(name)
                found.append(
                    result_codes.issue(
                        f"{path}.{mode}",
                        "access.absent",
                        f"access.{mode} is not declared; 'none' is a valid declaration that permits nothing",
                    )
                )
    return found, sorted(names)


def _check_sensitivity(resource, path, issues):
    sensitivity = resource.get("sensitivity")
    if not isinstance(sensitivity, dict):
        issues.append(result_codes.issue(f"{path}.sensitivity", "contract.type", "sensitivity must be an object"))
        return
    field_names = {str(field.get("name")) for field in resource.get("fields") or () if isinstance(field, dict)}
    for field_name, level in sorted(sensitivity.items()):
        if field_name not in field_names:
            issues.append(
                result_codes.issue(f"{path}.sensitivity.{field_name}", "contract.reference", "sensitivity names an undeclared field")
            )
        if level not in SENSITIVITY_LEVELS:
            issues.append(
                result_codes.issue(f"{path}.sensitivity.{field_name}", "contract.enum", f"sensitivity {level!r} is unknown")
            )


def _check_capabilities(resource, path, issues):
    capabilities = resource.get("capabilities")
    if not isinstance(capabilities, list):
        issues.append(result_codes.issue(f"{path}.capabilities", "contract.type", "capabilities must be a list"))
        return
    for index, capability in enumerate(capabilities):
        capability_path = f"{path}.capabilities[{index}]"
        if not isinstance(capability, dict):
            issues.append(result_codes.issue(capability_path, "contract.type", "a capability must be an object"))
            continue
        _require(capability, REQUIRED["capability"], capability_path, "key", issues)
        if not str(capability.get("id") or "").startswith("cap."):
            issues.append(result_codes.issue(f"{capability_path}.id", "contract.capability", "a capability id starts with 'cap.'"))
        if not isinstance(capability.get("assumption_id"), str):
            issues.append(
                result_codes.issue(
                    f"{capability_path}.assumption_id", "contract.type", "assumption_id must be a string ('' when none)"
                )
            )
        if capability.get("classification") not in CAPABILITY_CLASSES:
            issues.append(
                result_codes.issue(
                    f"{capability_path}.classification",
                    "contract.enum",
                    f"capability classification {capability.get('classification')!r} is unknown",
                )
            )
        for key in ("resources", "operation_ids"):
            if not isinstance(capability.get(key), list):
                issues.append(result_codes.issue(f"{capability_path}.{key}", "contract.type", f"{key} must be a list"))
        for operation in capability.get("operation_ids") or ():
            if not isinstance(operation, str) or "." not in operation:
                issues.append(
                    result_codes.issue(
                        f"{capability_path}.operation_ids",
                        "contract.operation",
                        "an operation id is '<resource>.<verb>'",
                    )
                )
                continue
            _, _, verb = operation.partition(".")
            if verb not in OPERATION_VERBS:
                issues.append(
                    result_codes.issue(
                        f"{capability_path}.operation_ids",
                        "contract.operation",
                        f"verb {verb!r} is outside the closed operation vocabulary",
                    )
                )


def _check_resource_provenance(resource, path, issues):
    provenance = resource.get("provenance")
    if not isinstance(provenance, dict):
        issues.append(result_codes.issue(f"{path}.provenance", "contract.type", "provenance must be an object"))
        return
    _require(provenance, REQUIRED["resource_provenance"], f"{path}.provenance", "key", issues)
    state = provenance.get("entity_state")
    if state not in ENTITY_STATES:
        issues.append(
            result_codes.issue(f"{path}.provenance.entity_state", "contract.enum", f"entity_state {state!r} is unknown")
        )
    for key in ("evidence", "assumption_ids"):
        if not isinstance(provenance.get(key), list):
            issues.append(result_codes.issue(f"{path}.provenance.{key}", "contract.type", f"{key} must be a list"))


def _check_workflows(contract, issues, version=CONTRACT_VERSION):
    workflows = contract.get("workflows")
    if not isinstance(workflows, list):
        issues.append(result_codes.issue("$.workflows", "contract.type", "workflows must be a list"))
        return
    resource_names = {str(item.get("name")) for item in contract.get("resources") or () if isinstance(item, dict)}
    seen = set()
    for index, workflow in enumerate(workflows):
        path = f"$.workflows[{index}]"
        if not isinstance(workflow, dict):
            issues.append(result_codes.issue(path, "contract.type", "a workflow must be an object"))
            continue
        _require(workflow, REQUIRED["workflow"], path, "key", issues)
        workflow_id = str(workflow.get("id") or "")
        if not workflow_id:
            issues.append(result_codes.issue(f"{path}.id", "contract.empty", "a workflow needs an id"))
        elif workflow_id in seen:
            issues.append(result_codes.issue(f"{path}.id", "contract.duplicate", f"workflow {workflow_id!r} is declared twice"))
        else:
            seen.add(workflow_id)
        if str(workflow.get("resource") or "") not in resource_names:
            issues.append(
                result_codes.issue(f"{path}.resource", "contract.reference", "the workflow names an undeclared resource")
            )
        if version != "1.0":
            actor = str(workflow.get("actor") or "")
            role_ids = {
                str(role.get("id"))
                for role in contract.get("roles") or ()
                if isinstance(role, dict) and role.get("id")
            }
            if not actor or actor not in role_ids:
                issues.append(
                    result_codes.issue(
                        f"{path}.actor",
                        "workflow.actor_role",
                        f"workflow actor {actor!r} is not a declared role id",
                    )
                )
        for position, approval_type in enumerate(workflow.get("required_approval_types") or ()):
            if approval_type not in APPROVAL_TYPES:
                issues.append(
                    result_codes.issue(
                        f"{path}.required_approval_types[{position}]",
                        "contract.enum",
                        f"approval type {approval_type!r} is unknown",
                    )
                )
        transitions = workflow.get("transitions")
        if not isinstance(transitions, list):
            issues.append(result_codes.issue(f"{path}.transitions", "contract.type", "transitions must be a list"))
            continue
        names = set()
        for position, transition in enumerate(transitions):
            transition_path = f"{path}.transitions[{position}]"
            if not isinstance(transition, dict):
                issues.append(result_codes.issue(transition_path, "contract.type", "a transition must be an object"))
                continue
            _require(transition, REQUIRED["transition"], transition_path, "key", issues)
            name = str(transition.get("name") or "")
            if not NAME_RE.match(name):
                issues.append(result_codes.issue(f"{transition_path}.name", "contract.name", f"{name!r} is not a transition name"))
            elif name in names:
                issues.append(result_codes.issue(f"{transition_path}.name", "contract.duplicate", f"transition {name!r} is declared twice"))
            else:
                names.add(name)
            for endpoint in ("from", "to"):
                if not isinstance(transition.get(endpoint), str) or not str(transition.get(endpoint) or "").strip():
                    issues.append(result_codes.issue(f"{transition_path}.{endpoint}", "contract.type", "a state name is required"))
            effects = transition.get("effects")
            if not isinstance(effects, list):
                issues.append(result_codes.issue(f"{transition_path}.effects", "contract.type", "effects must be a list"))
            else:
                for position_effect, effect in enumerate(effects):
                    if effect not in EFFECTS:
                        issues.append(
                            result_codes.issue(
                                f"{transition_path}.effects[{position_effect}]",
                                "contract.effect",
                                f"effect {effect!r} is outside the closed effect vocabulary",
                            )
                        )
            for flag in ("idempotency", "irreversible", "defaulted"):
                if flag in transition and not isinstance(transition[flag], bool):
                    issues.append(result_codes.issue(f"{transition_path}.{flag}", "contract.type", f"{flag} must be a boolean"))


def _check_roles(contract, issues, version=CONTRACT_VERSION):
    roles = contract.get("roles")
    if not isinstance(roles, list):
        issues.append(result_codes.issue("$.roles", "contract.type", "roles must be a list"))
        return
    resource_names = {str(item.get("name")) for item in contract.get("resources") or () if isinstance(item, dict)}
    seen = set()
    for index, role in enumerate(roles):
        path = f"$.roles[{index}]"
        if not isinstance(role, dict):
            issues.append(result_codes.issue(path, "contract.type", "a role must be an object"))
            continue
        _require(role, REQUIRED["role"], path, "key", issues)
        role_id = str(role.get("id") or "")
        if not role_id:
            issues.append(result_codes.issue(f"{path}.id", "contract.empty", "a role needs an id"))
        elif role_id in seen:
            issues.append(result_codes.issue(f"{path}.id", "contract.duplicate", f"role {role_id!r} is declared twice"))
        else:
            seen.add(role_id)
        if not isinstance(role.get("anonymous"), bool):
            issues.append(result_codes.issue(f"{path}.anonymous", "contract.type", "anonymous must be a boolean"))
        grants = role.get("grants")
        if not isinstance(grants, list):
            issues.append(result_codes.issue(f"{path}.grants", "contract.type", "grants must be a list"))
            continue
        for position, grant in enumerate(grants):
            grant_path = f"{path}.grants[{position}]"
            if not isinstance(grant, dict):
                issues.append(result_codes.issue(grant_path, "contract.type", "a grant must be an object"))
                continue
            _require(grant, REQUIRED["grant"], grant_path, "key", issues)
            if str(grant.get("resource") or "") not in resource_names:
                issues.append(result_codes.issue(f"{grant_path}.resource", "contract.reference", "the grant names an undeclared resource"))
            if grant.get("scope") not in GRANT_SCOPES:
                issues.append(result_codes.issue(f"{grant_path}.scope", "contract.enum", f"scope {grant.get('scope')!r} is unknown"))
            operations = grant.get("operations")
            if not isinstance(operations, list):
                issues.append(result_codes.issue(f"{grant_path}.operations", "contract.type", "operations must be a list"))
            for operation in operations or ():
                if operation not in OPERATION_VERBS:
                    issues.append(
                        result_codes.issue(
                            f"{grant_path}.operations", "contract.enum", f"operation {operation!r} is outside the closed vocabulary"
                        )
                    )
        if version != "1.0":
            for problem, code, message in access_module.role_issues(contract, role, path, version):
                issues.append(result_codes.issue(problem, code, message))


def _check_invariants(contract, issues):
    invariants = contract.get("invariants")
    if not isinstance(invariants, list):
        issues.append(result_codes.issue("$.invariants", "contract.type", "invariants must be a list"))
        return
    seen = set()
    for index, invariant in enumerate(invariants):
        path = f"$.invariants[{index}]"
        if not isinstance(invariant, dict):
            issues.append(result_codes.issue(path, "contract.type", "an invariant must be an object"))
            continue
        _require(invariant, REQUIRED["invariant"], path, "key", issues)
        identifier = str(invariant.get("id") or "")
        if not identifier:
            issues.append(result_codes.issue(f"{path}.id", "contract.empty", "an invariant needs an id"))
        elif identifier in seen:
            issues.append(result_codes.issue(f"{path}.id", "contract.duplicate", f"invariant {identifier!r} is declared twice"))
        else:
            seen.add(identifier)
        if invariant.get("enforced_by") not in ENFORCED_BY:
            issues.append(
                result_codes.issue(f"{path}.enforced_by", "contract.enum", f"enforced_by {invariant.get('enforced_by')!r} is unknown")
            )


def _check_provenance(contract, issues):
    provenance = contract.get("provenance")
    if not isinstance(provenance, dict):
        issues.append(result_codes.issue("$.provenance", "contract.type", "provenance must be an object"))
        return
    for key in ("evidence_index", "assumption_ledger"):
        if key not in provenance:
            issues.append(result_codes.issue(f"$.provenance.{key}", "contract.missing_key", f"'{key}' is required"))
        elif not isinstance(provenance[key], dict):
            issues.append(result_codes.issue(f"$.provenance.{key}", "contract.type", f"{key} must be an object"))


def _check_unknowns(contract, issues):
    unknowns = contract.get("unknowns")
    if not isinstance(unknowns, list):
        issues.append(result_codes.issue("$.unknowns", "contract.type", "unknowns must be a list"))
        return
    for index, unknown in enumerate(unknowns):
        path = f"$.unknowns[{index}]"
        if not isinstance(unknown, dict):
            issues.append(result_codes.issue(path, "contract.type", "an unknown must be an object"))
            continue
        for key in ("scope", "capability", "conclusive", "explanation"):
            if key not in unknown:
                issues.append(result_codes.issue(f"{path}.{key}", "contract.missing_key", f"'{key}' is required"))
        if "conclusive" in unknown and not isinstance(unknown["conclusive"], bool):
            issues.append(result_codes.issue(f"{path}.conclusive", "contract.type", "conclusive must be a boolean"))


def _check_integration(contract, issues):
    integration = contract.get("integration")
    if not isinstance(integration, dict):
        issues.append(result_codes.issue("$.integration", "contract.type", "integration must be an object"))
        return
    services = integration.get("external_services")
    if not isinstance(services, list):
        issues.append(result_codes.issue("$.integration.external_services", "contract.type", "external_services must be a list"))
        return
    for index, service in enumerate(services):
        path = f"$.integration.external_services[{index}]"
        if not isinstance(service, dict):
            issues.append(result_codes.issue(path, "contract.type", "an external service must be an object"))
            continue
        _require(service, REQUIRED["external_service"], path, "key", issues)
        if "approved" in service:
            issues.append(
                result_codes.issue(
                    f"{path}.approved",
                    "contract.payload_approval",
                    "an integration carries no approval flag; approval is a record in the sidecar",
                )
            )
        secrets = service.get("required_secrets")
        if not isinstance(secrets, list) or not all(isinstance(item, str) for item in secrets):
            issues.append(result_codes.issue(f"{path}.required_secrets", "contract.type", "required_secrets must be a list of names"))


WRITE_VERBS = ("create", "update", "delete", "transition")


def _check_operations(contract, issues):
    """Every declared operation must name a resource this contract declares.

    A write operation is also a statement about access: a contract that claims a
    resource is writable while its own access model says ``write: none`` is
    self-contradictory, and generating from it would either build a route nothing
    authorises or silently grant one. Both halves must agree before generation.
    """
    resources = {
        str(item.get("name")): item for item in contract.get("resources") or () if isinstance(item, dict) and item.get("name")
    }
    resource_names = set(resources)
    for operation in contract_operations(contract):
        resource, _, verb = operation.partition(".")
        if not resource or not verb:
            issues.append(
                result_codes.issue("$.resources", "contract.operation", f"operation {operation!r} is not '<resource>.<verb>'")
            )
            continue
        if resource not in resource_names:
            issues.append(
                result_codes.issue(
                    "$.resources", "contract.operation_resource", f"operation {operation!r} names an undeclared resource"
                )
            )
        if verb not in OPERATION_VERBS:
            issues.append(
                result_codes.issue("$.resources", "contract.operation_verb", f"operation {operation!r} has an unknown verb")
            )
            continue
        access = (resources.get(resource) or {}).get("access") or {}
        legacy = str(contract.get("contract_version")) == "1.0"
        mode = access.get("write") if legacy and verb in WRITE_VERBS else access.get(verb)
        if mode == "none" or mode is None:
            issues.append(
                result_codes.issue(
                    "$.resources",
                    "operation.access_undeclared",
                    f"operation {operation!r} names {verb!r} on {resource!r}, but the resource "
                    f"declares access.{'write' if legacy and verb in WRITE_VERBS else verb} "
                    "'none' (or not at all): the access model must allow it before the operation "
                    "may exist",
                )
            )


def _evidence_conflicts(contract, evidence):
    """Confirmed-operation conflicts: rung 3 must exist before rung 4 can.

    A contract may declare a ``read`` operation on the strength of the plan, but a
    ``create``/``update``/``delete``/``transition`` exists only when a recorded
    observation established it.  A missing sidecar, a missing record and a record
    whose subject no longer matches all produce ``operation.unconfirmed``.
    """
    if str(contract.get("contract_version")) == "1.0":
        return []
    declared = [
        operation
        for operation in contract_operations(contract)
        if operation.partition(".")[2] in WRITE_VERBS
    ]
    if not declared:
        return []
    from fullstack import operations as operations_module

    if evidence is None:
        return [
            result_codes.issue(
                "$.resources",
                "operation.unconfirmed",
                f"operation {operation!r} is declared but no confirmation evidence is supplied; "
                "a write affordance is not an operation",
            )
            for operation in declared
        ]
    checked = operations_module.validate_evidence(contract, evidence)
    if not checked.ok:
        return [
            result_codes.issue(item["path"], item["code"], item["message"])
            for item in checked.issues
        ]
    missing = operations_module.missing_confirmations(contract, evidence)
    return [
        result_codes.issue(
            "$.resources",
            "operation.unconfirmed",
            f"operation {operation!r} has no confirmed observation",
        )
        for operation in missing
    ]


# ------------------------------------------------------- against the plan
def _conflicts_with_plan(contract, plan):
    """Contradictions between a well-formed contract and the plan it derives from.

    A contract may *narrow* the plan (fewer resources, fewer fields, read-only
    access) and may never widen it: a resource the plan does not contain, a field
    of a type or name the plan does not support, or an operation the plan's
    evidence does not establish are all conflicts.
    """
    issues = []
    identity = contract.get("identity") or {}
    expected = plan_hash(plan)
    if str(identity.get("plan_sha256") or "") != expected:
        issues.append(
            result_codes.issue(
                "$.identity.plan_sha256",
                "contract.plan_hash_mismatch",
                "the contract names a different plan hash than the plan it was validated against",
            )
        )
    source = plan.get("source") or {}
    if str(identity.get("plan_id") or "") != str(source.get("plan_id") or ""):
        issues.append(
            result_codes.issue("$.identity.plan_id", "contract.plan_id_mismatch", "the contract names a different plan id")
        )

    plan_resources = {
        str(item.get("name")): item
        for item in plan.get("resources") or ()
        if isinstance(item, dict) and item.get("name")
    }
    # The plan's entities are the wider set an inferred resource may come from.
    plan_entities = {
        str(item.get("name")): item
        for item in plan.get("entities") or ()
        if isinstance(item, dict) and item.get("name")
    }
    for index, resource in enumerate(contract.get("resources") or ()):
        path = f"$.resources[{index}]"
        name = str(resource.get("name") or "")
        plan_resource = plan_resources.get(name)
        if plan_resource is None and name not in plan_entities:
            issues.append(
                result_codes.issue(
                    f"{path}.name",
                    "resource.undeclared",
                    f"resource {name!r} is not in the plan, so the contract invented it",
                )
            )
            continue
        declared = {
            str(field.get("name")): str(field.get("type"))
            for field in (plan_resource or {}).get("fields") or ()
            if isinstance(field, dict)
        }
        if not declared:
            entity = plan_entities.get(name) or {}
            declared = {
                str(field.get("name")): str(field.get("type"))
                for field in entity.get("fields") or ()
                if isinstance(field, dict) and field.get("type")
            }
        for position, field in enumerate(resource.get("fields") or ()):
            if not isinstance(field, dict):
                continue
            field_name = str(field.get("name") or "")
            if declared and field_name not in declared:
                issues.append(
                    result_codes.issue(
                        f"{path}.fields[{position}].name",
                        "resource.field_undeclared",
                        f"field {field_name!r} is not declared by the plan for resource {name!r}",
                    )
                )
            elif declared and declared[field_name] != str(field.get("type") or ""):
                issues.append(
                    result_codes.issue(
                        f"{path}.fields[{position}].type",
                        "resource.field_type_conflict",
                        f"the plan declares {declared[field_name]!r}, the contract says {field.get('type')!r}",
                    )
                )
        # Evidence ladder: an operation may only exist on a resource the evidence
        # establishes. A resource whose state is unknown is page content.
        state = str(((resource.get("provenance") or {}).get("entity_state")) or "")
        verbs = {
            operation.partition(".")[2]
            for operation in contract_operations(contract)
            if operation.partition(".")[0] == name
        }
        writes = verbs & {"create", "update", "delete", "transition"}
        if state == "unknown" and writes:
            issues.append(
                result_codes.issue(
                    f"{path}.provenance.entity_state",
                    "operation.unconfirmed",
                    f"resource {name!r} is unknown in the evidence but the contract claims write "
                    f"operation(s) {', '.join(sorted(writes))}",
                )
            )
    return issues


def plan_hash(plan):
    """The canonical plan hash, reusing the pipeline's one implementation."""
    from site_pipeline.approval import plan_sha256

    return plan_sha256(plan)


# ------------------------------------------------------------------ writing
def write_contract(audit_dir, contract, hashes=None):
    """Write the payload and (optionally) its hashes sidecar inside ``audit_dir``.

    Every target goes through :func:`site_pipeline.artifacts.assert_target`, so a
    name that escapes the audit directory is refused rather than written.
    """
    target = assert_target(audit_dir, CONTRACT_FILE)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(contract, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    written = {"contract": str(target)}
    if hashes is not None:
        hashes_target = assert_target(audit_dir, HASHES_FILE)
        hashes_target.write_text(
            json.dumps(hashes, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
        )
        written["hashes"] = str(hashes_target)
    return written


def read_contract(audit_dir):
    """Load ``app_contract.json``; a missing or unreadable file is ``None``."""
    path = assert_target(audit_dir, CONTRACT_FILE)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_json(audit_dir, name):
    path = assert_target(audit_dir, name)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def is_hash(value):
    return bool(HASH_PATTERN.match(str(value or "")))
