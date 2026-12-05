"""The generation gate and the immutable input every emitter receives.

The gate is deliberately a *re-check*, not a trust boundary handed forward: a
sealed directory may have been edited after sealing, an approval file may have
been replaced, or a caller may be holding a path rather than a contract. So the
gate repeats every check the lifecycle already makes and adds the generation
specific ones (relations resolve, a transition has a status column, every
generated effect is one this phase can actually emit).

The value it returns, :class:`GenerationInput`, contains only frozen dataclasses,
tuples and frozensets. Emitters therefore cannot mutate the specification, and
the TypeScript client, the OpenAPI document, the Django routes and the services
are all projections of the *same* endpoint list built once in
:mod:`fullstack.generation.api`.
"""

import copy
from dataclasses import dataclass, field

from fullstack import access as access_module
from fullstack import approvals as approval_module
from fullstack import contract as contract_module
from fullstack import lifecycle
from fullstack import operations as operations_module
from fullstack import results as result_codes

GENERATION_PHASE = "B2.3.4"

# Effects this phase can emit honestly. A transition asking for anything else is
# refused rather than generated as a no-op.
SUPPORTED_EFFECTS = ("update_status",)

# Field types the backend emitter maps with no guessing.
SUPPORTED_FIELD_TYPES = ("str", "text", "int", "float", "decimal", "bool", "date", "datetime")

OWNERSHIP_FIELD_TYPES = ("int",)


@dataclass(frozen=True)
class FieldSpec:
    name: str
    type: str
    required: bool


@dataclass(frozen=True)
class RelationSpec:
    """A declared relation: ``name`` is the field, ``to`` the target resource."""

    name: str
    to: str
    kind: str
    on_delete: str


@dataclass(frozen=True)
class AccessSpec:
    read: str = "none"
    create: str = "none"
    update: str = "none"
    delete: str = "none"
    transition: str = "none"

    def mode(self, verb):
        return getattr(self, verb, "none")


@dataclass(frozen=True)
class ResourceSpec:
    id: str
    name: str
    model: str
    app: str
    label: str
    fields: tuple
    relations: tuple
    natural_key: tuple
    states: tuple
    initial: str
    ownership_kind: str
    owner_field: str
    tenant_field: str
    access: AccessSpec
    operations: frozenset
    sensitivity: tuple

    def fields_for(self, level):
        return tuple(name for name, value in self.sensitivity if value == level)

    @property
    def status_field(self):
        return "status" if "status" in {item.name for item in self.fields} else ""


@dataclass(frozen=True)
class TransitionSpec:
    name: str
    source: str
    target: str
    effects: tuple
    irreversible: bool


@dataclass(frozen=True)
class WorkflowSpec:
    id: str
    name: str
    resource: str
    actor_role: str
    actor_principal: str
    transitions: tuple


@dataclass(frozen=True)
class RoleSpec:
    id: str
    name: str
    anonymous: bool
    principal: str


@dataclass(frozen=True)
class ProjectSpec:
    django_project: str
    project_name: str
    apps: tuple
    source_url: str
    contract_id: str
    payload_sha256: str


@dataclass(frozen=True)
class GenerationInput:
    """Everything generation may read. No dictionaries from the caller."""

    project: ProjectSpec
    resources: tuple
    workflows: tuple
    roles: tuple
    invariants: tuple

    def resource(self, name):
        for resource in self.resources:
            if resource.name == name:
                return resource
        raise KeyError(name)

    @property
    def resource_names(self):
        return tuple(resource.name for resource in self.resources)

    def operations(self):
        found = []
        for resource in self.resources:
            for verb in ("read", "create", "update", "delete", "transition"):
                if f"{resource.name}.{verb}" in resource.operations:
                    found.append(f"{resource.name}.{verb}")
        return tuple(sorted(found))


@dataclass(frozen=True)
class Prepared:
    """A gate outcome: either a refusal, or the immutable generation input."""

    result: object
    input: object = None
    details: dict = field(default_factory=dict)

    @property
    def ok(self):
        return bool(self.result is not None and self.result.ok)


def _refuse(code, message, issues=(), **details):
    return Prepared(result_codes.refused(code, message, issues, **details))


def _invalid(path, code, message):
    return result_codes.issue(path, code, message)


def _access_spec(resource):
    modes = access_module.effective_modes(resource)
    return AccessSpec(
        read=str(modes.get("read", "none")),
        create=str(modes.get("create", "none")),
        update=str(modes.get("update", "none")),
        delete=str(modes.get("delete", "none")),
        transition=str(modes.get("transition", "none")),
    )


def _role_principal(contract, role_id):
    for role in contract.get("roles") or ():
        if isinstance(role, dict) and str(role.get("id")) == role_id:
            principal = str(role.get("principal") or "")
            if not principal:
                principal = "anonymous" if role.get("anonymous") else "authenticated"
            return principal
    return ""


def _consistency_issues(contract, resources):
    """Generation-time consistency: the contract validated, but can it be built?"""
    issues = []
    by_name = {resource.name: resource for resource in resources}
    for resource in resources:
        field_names = {item.name for item in resource.fields}
        owner_fields = set()
        if resource.owner_field:
            owner_fields.add(resource.owner_field)
        for name in (resource.owner_field, resource.tenant_field):
            if not name:
                continue
            field = next((item for item in resource.fields if item.name == name), None)
            if field is None:
                issues.append(
                    _invalid(
                        f"$.resources[{resource.name}].ownership",
                        "generation.ownership_field",
                        f"ownership names {name!r}, which is not a declared field",
                    )
                )
            elif field.type not in OWNERSHIP_FIELD_TYPES:
                issues.append(
                    _invalid(
                        f"$.resources[{resource.name}].ownership",
                        "generation.ownership_type",
                        f"ownership field {name!r} is {field.type!r}; a server-side identity is an "
                        "integer, so carry the identity as int",
                    )
                )
        for name in resource.natural_key:
            if name not in field_names:
                issues.append(
                    _invalid(
                        f"$.resources[{resource.name}].identity",
                        "generation.natural_key",
                        f"natural key names {name!r}, which is not a declared field",
                    )
                )
        for relation in resource.relations:
            if relation.to not in by_name:
                issues.append(
                    _invalid(
                        f"$.resources[{resource.name}].relations",
                        "generation.relation_target",
                        f"relation {relation.name!r} points at {relation.to!r}, which is not declared",
                    )
                )
            if relation.name in field_names:
                issues.append(
                    _invalid(
                        f"$.resources[{resource.name}].relations",
                        "generation.relation_field",
                        f"relation {relation.name!r} collides with a declared scalar field",
                    )
                )
        if resource.tenant_field and resource.access.mode("read") == "public":
            issues.append(
                _invalid(
                    f"$.resources[{resource.name}].access.read",
                    "generation.tenant_public_read",
                    "a tenant-scoped resource cannot be publicly readable: an unauthenticated list "
                    "has no tenant identity to filter by",
                )
            )
        for verb in ("update", "delete", "transition"):
            if f"{resource.name}.{verb}" in resource.operations and f"{resource.name}.read" not in resource.operations:
                issues.append(
                    _invalid(
                        f"$.resources[{resource.name}]",
                        "generation.operation_read",
                        f"{resource.name}.{verb} needs {resource.name}.read: an object verb reads the row "
                        "before it changes or removes it, and that read must itself be approved",
                    )
                )
        for verb in ("transition", "delete", "update", "create"):
            if f"{resource.name}.{verb}" in resource.operations and resource.access.mode(verb) == "none":
                issues.append(
                    _invalid(
                        f"$.resources[{resource.name}].access",
                        "generation.operation_access",
                        f"operation {resource.name}.{verb} is declared but access.{verb} is 'none'",
                    )
                )
        if resource.access.mode("transition") != "none" and not resource.states:
            issues.append(
                _invalid(
                    f"$.resources[{resource.name}].lifecycle",
                    "generation.transition_states",
                    "a transition needs declared lifecycle states to move between",
                )
            )
        transitions = [item for item in resource.operations if item.endswith(".transition")]
        if transitions and not resource.status_field:
            issues.append(
                _invalid(
                    f"$.resources[{resource.name}].fields",
                    "generation.transition_field",
                    "a transition needs a declared 'status' field to hold the lifecycle state; a "
                    "generated transition with nowhere to write would be a fake transition",
                )
            )
    return issues


def _workflow_issues(contract, resources, workflows):
    issues = []
    by_name = {resource.name: resource for resource in resources}
    for workflow in workflows:
        resource = by_name.get(workflow.resource)
        if resource is None:
            issues.append(
                _invalid("$.workflows", "generation.workflow_resource", f"{workflow.id} names an undeclared resource")
            )
            continue
        if f"{resource.name}.transition" not in resource.operations:
            issues.append(
                _invalid(
                    "$.workflows",
                    "generation.workflow_operation",
                    f"{workflow.id} is approved, but {resource.name}.transition is not a declared operation",
                )
            )
        states = set(resource.states)
        for transition in workflow.transitions:
            if transition.source not in states or transition.target not in states:
                issues.append(
                    _invalid(
                        "$.workflows",
                        "generation.workflow_state",
                        f"{workflow.id}.{transition.name} moves between states the resource does not declare",
                    )
                )
            unsupported = [effect for effect in transition.effects if effect not in SUPPORTED_EFFECTS]
            if unsupported:
                issues.append(
                    _invalid(
                        f"$.workflows[{workflow.id}]",
                        "generation.effect_unsupported",
                        f"transition {transition.name!r} asks for {', '.join(unsupported)}; this phase "
                        "emits update_status only, and will not generate a silent no-op",
                    )
                )
    return issues


def _unsupported_declaration_issues(contract):
    """Contract features this phase cannot emit honestly.

    Each of these is a promise the generated application would silently break:
    a declared database constraint, a transition guard, or a workflow
    precondition. Refusing is the only non-fake option.
    """
    issues = []
    for index, resource in enumerate(contract.get("resources") or ()):
        if resource.get("constraints"):
            issues.append(
                _invalid(
                    f"$.resources[{index}].constraints",
                    "generation.constraints_unsupported",
                    "the contract declares database constraints; contract 1.1 has no closed constraint "
                    "vocabulary, so this phase cannot emit them and will not drop them silently",
                )
            )
    for index, workflow in enumerate(contract.get("workflows") or ()):
        if workflow.get("preconditions"):
            issues.append(
                _invalid(
                    f"$.workflows[{index}].preconditions",
                    "generation.precondition_unsupported",
                    "a workflow precondition is declared but this phase emits no precondition language; "
                    "generating the transition anyway would be a fake guard",
                )
            )
        if workflow.get("invariants"):
            issues.append(
                _invalid(
                    f"$.workflows[{index}].invariants",
                    "generation.invariant_unsupported",
                    "a workflow invariant is declared but this phase emits no invariant enforcement",
                )
            )
        for position, transition in enumerate(workflow.get("transitions") or ()):
            if str(transition.get("guard") or "").strip():
                issues.append(
                    _invalid(
                        f"$.workflows[{index}].transitions[{position}].guard",
                        "generation.guard_unsupported",
                        "a transition guard is declared but this phase emits no guard language",
                    )
                )
    return issues


def _integration_issues(contract):
    services = (contract.get("integration") or {}).get("external_services") or []
    if not services:
        return []
    return [
        _invalid(
            "$.integration.external_services",
            "generation.integration_unsupported",
            "external services are approved as declarations but this phase does not emit integration "
            "code; generating a stub would claim a feature that does not exist",
        )
    ]


def _build_resources(contract):
    resources = []
    for item in contract.get("resources") or ():
        fields = tuple(
            FieldSpec(
                name=str(field.get("name")),
                type=str(field.get("type")),
                required=bool(field.get("required")),
            )
            for field in item.get("fields") or ()
        )
        relations = tuple(
            RelationSpec(
                name=str(relation.get("from")),
                to=str(relation.get("to")),
                kind=str(relation.get("kind")),
                on_delete=str(relation.get("on_delete")),
            )
            for relation in item.get("relations") or ()
        )
        identity = item.get("identity") or {}
        natural_key = tuple(str(name) for name in identity.get("natural_key") or ())
        operations = set()
        for capability in item.get("capabilities") or ():
            operations.update(str(value) for value in capability.get("operation_ids") or ())
        lifecycle_block = item.get("lifecycle") or {}
        ownership = item.get("ownership") or {}
        resources.append(
            ResourceSpec(
                id=str(item.get("id")),
                name=str(item.get("name")),
                model=str(item.get("model")),
                app=str(item.get("app")),
                label=str(identity.get("label") or item.get("name")),
                fields=fields,
                relations=relations,
                natural_key=natural_key,
                states=tuple(str(state) for state in lifecycle_block.get("status_states") or ()),
                initial=str(lifecycle_block.get("initial") or ""),
                ownership_kind=str(ownership.get("kind") or "none"),
                owner_field=str(ownership.get("field") or ""),
                tenant_field=str(ownership.get("tenant_field") or ""),
                access=_access_spec(item),
                operations=frozenset(operations),
                sensitivity=tuple(
                    sorted((str(name), str(level)) for name, level in (item.get("sensitivity") or {}).items())
                ),
            )
        )
    return tuple(resources)


def _build_workflows(contract):
    workflows = []
    for item in contract.get("workflows") or ():
        actor = str(item.get("actor") or "")
        transitions = tuple(
            TransitionSpec(
                name=str(transition.get("name")),
                source=str(transition.get("from")),
                target=str(transition.get("to")),
                effects=tuple(str(effect) for effect in transition.get("effects") or ()),
                irreversible=bool(transition.get("irreversible")),
            )
            for transition in item.get("transitions") or ()
        )
        workflows.append(
            WorkflowSpec(
                id=str(item.get("id")),
                name=str(item.get("name")),
                resource=str(item.get("resource")),
                actor_role=actor,
                actor_principal=_role_principal(contract, actor),
                transitions=tuple(sorted(transitions, key=lambda entry: entry.name)),
            )
        )
    return tuple(sorted(workflows, key=lambda entry: entry.id))


def _build_roles(contract):
    roles = []
    for item in contract.get("roles") or ():
        principal = str(item.get("principal") or "")
        if not principal:
            principal = "anonymous" if item.get("anonymous") else "authenticated"
        roles.append(
            RoleSpec(
                id=str(item.get("id")),
                name=str(item.get("name")),
                anonymous=bool(item.get("anonymous")),
                principal=principal,
            )
        )
    return tuple(sorted(roles, key=lambda entry: entry.id))


def prepare(audit_dir, plan=None):
    """Validate the sealed directory and return immutable generation input."""
    contract = contract_module.read_contract(audit_dir)
    if contract is None:
        return Prepared(
            result_codes.blocked(result_codes.SCHEMA_INVALID, "there is no contract to generate from")
        )
    version = str(contract.get("contract_version"))
    if version != contract_module.CONTRACT_VERSION:
        return _refuse(
            result_codes.SCHEMA_INVALID,
            f"full-stack generation consumes contract_version {contract_module.CONTRACT_VERSION}; "
            f"this directory holds {version}. Migrate the contract explicitly rather than letting the "
            "generator guess what the older document meant",
            [_invalid("$.contract_version", "generation.contract_version", version)],
        )

    # The lifecycle is the first gate, never a formality: it verifies the seal,
    # the approval-set hash, the evidence hash and the derived state.
    started = lifecycle.begin_generation(audit_dir, plan)
    if not started.ok:
        return Prepared(result=started)

    evidence = operations_module.read_evidence(audit_dir) or operations_module.empty_document(contract)
    validated = contract_module.validate_contract(contract, plan, evidence=evidence)
    if not validated.ok:
        return Prepared(result=validated)

    records = contract_module.read_json(audit_dir, contract_module.APPROVALS_FILE)
    records = (records or {}).get("approvals") if isinstance(records, dict) else ()
    checked = approval_module.validate_approvals(contract, records or (), evidence=evidence)
    if not checked.result.ok:
        return Prepared(result=checked.result)

    gaps = approval_module.coverage_gaps(contract, checked.approvals, evidence)
    for key, code, path, message in (
        ("resources", result_codes.MISSING_APPROVED_SCHEMA, "$.resources", "a resource has no covering approval"),
        ("workflows", result_codes.MISSING_APPROVED_SCHEMA, "$.workflows", "a workflow has no covering approval"),
        ("unapproved_operations", result_codes.APPROVAL_REJECTED, "$.resources", "a confirmed operation is not named by any approval"),
        ("operations", result_codes.APPROVAL_REJECTED, "$.resources", "a destructive operation has no destructive approval"),
        ("unconfirmed_operations", result_codes.APPROVAL_REJECTED, "$.resources", "a write operation has no confirmed observation"),
        ("unpinned_operations", result_codes.APPROVAL_REJECTED, "$.resources", "a write operation is not pinned to its observation"),
    ):
        if gaps.get(key):
            value = gaps[key]
            if isinstance(value, int):
                value = ["external_services"] if value else []
                if not value:
                    continue
            return Prepared(
                result_codes.blocked(
                    code,
                    message,
                    [_invalid(path, "generation.uncovered", str(item)) for item in value],
                    uncovered=value,
                )
            )

    resources = _build_resources(contract)
    issues = _consistency_issues(contract, resources)
    issues.extend(_workflow_issues(contract, resources, _build_workflows(contract)))
    issues.extend(_integration_issues(contract))
    issues.extend(_unsupported_declaration_issues(contract))
    if issues:
        return _refuse(
            result_codes.SCHEMA_CONFLICT,
            "the contract is approved but cannot be generated as described",
            issues,
        )

    identity = contract.get("identity") or {}
    project_block = contract.get("project") or {}
    project = ProjectSpec(
        django_project=str(project_block.get("django_project")),
        project_name=str(identity.get("project_name") or project_block.get("django_project")),
        apps=tuple(str(app) for app in project_block.get("apps") or ()),
        source_url=str(identity.get("source_url") or ""),
        contract_id=str(contract.get("contract_id") or ""),
        payload_sha256=contract_module.payload_hash(contract),
    )
    generation_input = GenerationInput(
        project=project,
        resources=resources,
        workflows=_build_workflows(contract),
        roles=_build_roles(contract),
        invariants=tuple(
            (str(item.get("id")), str(item.get("statement")), str(item.get("enforced_by")))
            for item in contract.get("invariants") or ()
        ),
    )
    return Prepared(
        result=started,
        input=generation_input,
        details={
            "contract_id": project.contract_id,
            "payload_sha256": project.payload_sha256,
            "resources": [resource.name for resource in resources],
            "operations": list(generation_input.operations()),
        },
    )


__all__ = [
    "AccessSpec",
    "FieldSpec",
    "GenerationInput",
    "GENERATION_PHASE",
    "Prepared",
    "ProjectSpec",
    "RelationSpec",
    "ResourceSpec",
    "RoleSpec",
    "TransitionSpec",
    "WorkflowSpec",
    "prepare",
]
