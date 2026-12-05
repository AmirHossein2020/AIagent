"""URL → ApplicationContract intake (B2.3.5).

The static pipeline already answers "what does this website look like"; the
contract layer already answers "what application may be generated". This module is
the missing seam between them and nothing more:

    URL (or a recorded plan) → inspection → plan → analysis → decision
        → draft contract (fullstack.draft, unchanged)
        → owner facts (access, ownership, roles, workflows: explicitly supplied)
        → confirmed observations (fullstack.operations, unchanged)
        → validate + hashes + approval requests (fullstack.lifecycle, unchanged)

Three properties are load-bearing:

**No architecture is invented here.** ``site_semantics.architecture.decide`` owns
that decision. A ``frontend_only`` run is routed back to the existing static
pipeline with ``refused.route_architecture_mismatch`` and *nothing is written*; a
``needs_user_input`` run stops with ``blocked.needs_user_input`` and the questions
the analysis already produced. Only a ``full_stack`` decision drafts a contract.

**Nothing is approved here.** The strongest artefact this module writes is
``approval_requests.json``. There is no branch that records an approval, and the
only way to write one is :func:`fullstack.lifecycle.record_approvals`.

**Nothing is inferred twice.** Resources, fields and provenance come from
:func:`fullstack.draft.draft_contract`, which reads the plan and the analysis.
Owner facts may add columns, access modes, ownership, roles and workflows — they
may not add a resource the plan did not observe, and every write operation must
arrive with a completed observation that
:func:`fullstack.operations.record_confirmation` independently judges.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from site_pipeline import artifacts as pipeline_artifacts
from site_semantics import analyze, decide, validate_semantics
from website_plan import validate_plan

from fullstack import contract as contract_module
from fullstack import draft as draft_module
from fullstack import lifecycle, operations as operations_module
from fullstack import results as result_codes

FACTS_VERSION = "1.0"
FACT_KEYS = ("facts_version", "resources", "roles", "workflows", "project")
RESOURCE_FACT_KEYS = ("access", "ownership", "lifecycle", "identity", "sensitivity", "fields")
OPERATION_FACT_KEYS = ("operation_id", "observation", "workflow", "capability_id")


class IntakeError(ValueError):
    """The intake cannot proceed; ``stage`` names where it stopped."""

    def __init__(self, stage, detail):
        self.stage = stage
        self.detail = detail
        super().__init__(f"{stage}: {detail}")


@dataclass
class Inspection:
    """What one URL run established, before any contract exists."""

    plan: dict
    analysis: dict
    decision: dict


@dataclass
class Intake:
    """One intake outcome: the audit directory plus what it now contains."""

    result: object
    audit_dir: Path
    plan: dict = field(default_factory=dict)
    analysis: dict = field(default_factory=dict)
    decision: dict = field(default_factory=dict)
    contract: dict = field(default_factory=dict)
    evidence: dict = field(default_factory=dict)
    state: str = ""
    requests: list = field(default_factory=list)

    @property
    def ok(self):
        return bool(self.result.ok)


# --------------------------------------------------------------- inspection
def load_plan(url=None, *, plan_path=None, artifacts_dir=None, max_pages=8, max_depth=1, timeout=180.0, log=None):
    """The plan for ``url``, or a recorded plan from ``plan_path``.

    A URL goes through the pipeline's own Phase 1–4 stages (inspection, spec,
    plan); a recorded plan is the documented offline path and is never re-inspected.
    """
    if plan_path is not None:
        path = Path(plan_path)
        if not path.exists():
            raise IntakeError("plan", f"the plan file {path} does not exist")
        try:
            plan = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise IntakeError("plan", f"the plan file could not be read: {error}") from error
        if not isinstance(plan, dict) or "plan_version" not in plan:
            raise IntakeError("plan", f"{path} is not a website plan")
        return plan
    if url is None:
        raise IntakeError("plan", "an intake needs a URL or a recorded plan")
    from website_inspired.generate import GenerationError, load_plan as pipeline_load_plan

    try:
        return pipeline_load_plan(
            url,
            artifacts_dir=artifacts_dir,
            max_pages=max_pages,
            max_depth=max_depth,
            timeout=timeout,
            log=log or (lambda message: None),
        )
    except (GenerationError, ValueError, OSError) as error:
        raise IntakeError("inspection", str(error)) from error


def inspect(url=None, *, plan_path=None, approvals_path=None, artifacts_dir=None, max_pages=8, max_depth=1, timeout=180.0, log=None):
    """Plan → analysis → decision, each validated before the next step.

    ``approvals_path`` is the existing site-pipeline ledger: entries bound to this
    plan's canonical hash are what can turn an unapproved storage requirement into
    a full-stack decision. An unbound or rejected entry authorises nothing.
    """
    plan = load_plan(
        url,
        plan_path=plan_path,
        artifacts_dir=artifacts_dir,
        max_pages=max_pages,
        max_depth=max_depth,
        timeout=timeout,
        log=log,
    )
    report = validate_plan(plan)
    if not report.ok:
        first = report.errors[0]
        raise IntakeError("plan", f"the website plan does not validate ({first.code} at {first.path}: {first.message})")

    ledger = None
    ledger_rejected = ()
    if approvals_path is not None:
        from site_pipeline import approval as pipeline_approval

        try:
            document = pipeline_approval.read_approvals(approvals_path)
        except pipeline_approval.ApprovalBindingError as error:
            raise IntakeError("approvals", str(error)) from error
        ledger, _identity = pipeline_approval.bind(document, plan)
        ledger_rejected = pipeline_approval.rejected(ledger)

    try:
        analysis = analyze(plan, ledger=ledger, ledger_rejected=ledger_rejected)
    except Exception as error:  # noqa: BLE001 - analysis must fail closed
        raise IntakeError("analysis", f"semantic analysis failed: {error}") from error
    semantics = validate_semantics(analysis, plan)
    if not semantics.ok:
        first = semantics.errors[0]
        raise IntakeError("analysis", f"the semantic analysis does not validate ({first.code} at {first.path})")

    try:
        decision = decide(analysis)
    except Exception as error:  # noqa: BLE001 - a decision bug must not crash a run
        raise IntakeError("decision", f"the architecture decision failed: {error}") from error
    return Inspection(plan=plan, analysis=analysis, decision=decision)


def classification_of(inspection):
    """The contract's classification, from the decision that was actually made.

    The class is 3 (a functional product) only because the decision says
    ``full_stack``; the basis stays ``inferred`` because nothing here observed the
    backend, and the evidence is the decision's own citations.
    """
    decision = inspection.decision
    evidence = [str(item) for item in decision.get("evidence") or () if isinstance(item, str)]
    confidence = decision.get("confidence")
    if not isinstance(confidence, (int, float)):
        confidence = 0.0
    return {
        "class": 3 if decision.get("architecture") == "full_stack" else 1,
        "architecture": "full_stack",
        "basis": "inferred",
        "evidence": evidence[:12],
        "confidence": round(float(confidence), 4),
    }


# -------------------------------------------------- rung 3 → rung 4 seam
def materialize_observed_resources(contract, plan, analysis, entries):
    """Promote an entity to a resource once a write to it was actually confirmed.

    The plan deliberately refuses to turn a listing or an authoring *form* into a
    writable resource (rung 2). A confirmed observation is rung 3, so the entity
    the observation named may now be projected as a resource — using only the
    fields the recorded form produced and the evidence the analysis cites. The
    operation itself is still added later, and only by
    :func:`record_operations`, which judges the record.
    """
    from core.domain import NAME_RE, RESERVED_FIELD_NAMES, SCALAR_TYPES

    confirmed = {
        str(entry.get("operation_id") or "").partition(".")[0]
        for entry in entries or ()
        if isinstance(entry, dict) and entry.get("operation_id")
    }
    entities = {
        str(item.get("name")): item
        for item in analysis.get("entities") or ()
        if isinstance(item, dict) and item.get("name")
    }
    apps = list((contract.get("project") or {}).get("apps") or [])
    added = []
    for name in sorted(confirmed - {str(item.get("name")) for item in contract.get("resources") or ()}):
        entity = entities.get(name)
        if entity is None:
            continue
        resource = draft_module._resource_provenance(plan, analysis, name)
        fields = []
        for field in entity.get("fields") or ():
            if not isinstance(field, dict):
                continue
            field_name = str(field.get("name") or "")
            field_type = str(field.get("type") or "")
            if not NAME_RE.match(field_name) or field_name in RESERVED_FIELD_NAMES:
                continue
            if field_type not in SCALAR_TYPES:
                continue
            fields.append(
                {
                    "name": field_name,
                    "type": field_type,
                    "required": bool(field.get("required")),
                    "provenance": {
                        "basis": "observed",
                        "evidence": [
                            str(reference)
                            for reference in entity.get("evidence") or ()
                            if isinstance(reference, str)
                        ],
                    },
                }
            )
        if not fields:
            continue
        contract.setdefault("resources", []).append(
            {
                "id": f"res.{name}",
                "name": name,
                "model": name,
                "app": name,
                "identity": {"label": name.replace("_", " ").title(), "natural_key": []},
                "fields": sorted(fields, key=lambda entry: entry["name"]),
                "relations": [],
                "constraints": [],
                "lifecycle": {"status_states": [], "initial": ""},
                "ownership": {"kind": "none", "field": "", "tenant_field": ""},
                "access": {verb: "none" for verb in contract_module.ACCESS_VERBS},
                "sensitivity": {},
                "capabilities": [
                    {
                        "id": f"cap.{name}_management",
                        "classification": "observed",
                        "assumption_id": "",
                        "resources": [name],
                        "operation_ids": [],
                    }
                ],
                "provenance": {
                    "entity_state": "observed",
                    "evidence": list(resource.get("evidence") or entity.get("page_ids") or ()),
                    "assumption_ids": [],
                },
            }
        )
        if name not in apps:
            apps.append(name)
        added.append(name)
    if added:
        contract.setdefault("project", {})["apps"] = sorted(apps)
        contract["resources"].sort(key=lambda item: str(item.get("name")))
    return added


# ------------------------------------------------------------- owner facts
def _invalid(path, code, message):
    return result_codes.issue(path, code, message)


def _resource_named(contract, name):
    for resource in contract.get("resources") or ():
        if isinstance(resource, dict) and str(resource.get("name")) == str(name):
            return resource
    return None


def apply_facts(contract, facts):
    """Apply owner-authored facts, refusing anything that is not an explicit claim.

    Returns an ordered list of issues; an empty list means every fact applied.
    Nothing is inferred from a fact: a value the contract's validator rejects is
    reported here, not repaired.
    """
    issues = []
    if facts is None:
        return issues
    if not isinstance(facts, dict):
        return [_invalid("$.facts", "intake.facts_type", "owner facts must be an object")]
    for key in sorted(facts):
        if key not in FACT_KEYS:
            issues.append(_invalid(f"$.facts.{key}", "intake.unknown_key", f"'{key}' is not an owner fact"))

    for path, value in sorted((facts.get("resources") or {}).items()):
        resource = _resource_named(contract, path)
        if resource is None:
            issues.append(
                _invalid(
                    f"$.facts.resources.{path}",
                    "intake.unknown_resource",
                    f"the plan established no resource named {path!r}; a fact may narrow the plan, "
                    "never invent a resource",
                )
            )
            continue
        if not isinstance(value, dict):
            issues.append(_invalid(f"$.facts.resources.{path}", "intake.fact_type", "a resource fact must be an object"))
            continue
        for key in sorted(value):
            if key not in RESOURCE_FACT_KEYS:
                issues.append(
                    _invalid(f"$.facts.resources.{path}.{key}", "intake.unknown_key", f"'{key}' is not a resource fact")
                )
        if "access" in value:
            declared = dict(resource.get("access") or {})
            for verb, mode in sorted((value.get("access") or {}).items()):
                if verb not in contract_module.ACCESS_VERBS:
                    issues.append(
                        _invalid(
                            f"$.facts.resources.{path}.access.{verb}",
                            "intake.access_verb",
                            f"'{verb}' is not an access verb",
                        )
                    )
                    continue
                declared[verb] = mode
            resource["access"] = declared
        if "ownership" in value:
            resource["ownership"] = dict(value["ownership"])
        if "lifecycle" in value:
            resource["lifecycle"] = dict(value["lifecycle"])
        if "identity" in value:
            identity = dict(resource.get("identity") or {})
            identity.update(value["identity"])
            resource["identity"] = identity
        if "sensitivity" in value:
            resource["sensitivity"] = dict(value["sensitivity"])
        for position, addition in enumerate(value.get("fields") or ()):
            if not isinstance(addition, dict) or not str(addition.get("name") or ""):
                issues.append(
                    _invalid(
                        f"$.facts.resources.{path}.fields[{position}]",
                        "intake.field_fact",
                        "an added field needs a name, a type, required and provenance",
                    )
                )
                continue
            existing = {str(entry.get("name")) for entry in resource.get("fields") or () if isinstance(entry, dict)}
            if str(addition["name"]) in existing:
                issues.append(
                    _invalid(
                        f"$.facts.resources.{path}.fields[{position}].name",
                        "intake.field_duplicate",
                        f"{addition['name']!r} is already a field of {path!r}",
                    )
                )
                continue
            resource.setdefault("fields", []).append(dict(addition))
            resource["fields"].sort(key=lambda entry: str(entry.get("name")))

    if "roles" in facts:
        contract["roles"] = [dict(entry) for entry in facts.get("roles") or ()]
    if "workflows" in facts:
        contract["workflows"] = [dict(entry) for entry in facts.get("workflows") or ()]
    if "project" in facts:
        project = dict(contract.get("project") or {})
        project.update(facts.get("project") or {})
        contract["project"] = project
    return issues


def _capability_for(contract, resource_name, capability_id=""):
    resource = _resource_named(contract, resource_name)
    for capability in resource.get("capabilities") or ():
        if isinstance(capability, dict) and (not capability_id or capability.get("id") == capability_id):
            return capability
    if capability_id:
        return None
    capability = {
        "id": f"cap.{resource_name}_management",
        "classification": "observed",
        "assumption_id": "",
        "resources": [resource_name],
        "operation_ids": [],
    }
    resource.setdefault("capabilities", []).append(capability)
    return capability


def record_operations(contract, entries):
    """Record each owner-supplied observation as evidence, and wire the operation.

    Returns ``(issues, document)``. An operation only becomes declared when its
    access verb was declared first *and* its observation is judged ``confirmed`` by
    :mod:`fullstack.operations`; a form, a button or an owner's expectation is not
    accepted as evidence.
    """
    issues = []
    document = operations_module.empty_document(contract)
    for position, entry in enumerate(entries or ()):
        path = f"$.facts.operations[{position}]"
        if not isinstance(entry, dict):
            issues.append(_invalid(path, "intake.operation_fact", "an operation fact must be an object"))
            continue
        for key in sorted(entry):
            if key not in OPERATION_FACT_KEYS:
                issues.append(_invalid(f"{path}.{key}", "intake.unknown_key", f"'{key}' is not an operation fact"))
        operation_id = str(entry.get("operation_id") or "")
        resource_name, _, verb = operation_id.partition(".")
        resource = _resource_named(contract, resource_name)
        if resource is None or verb not in contract_module.OPERATION_VERBS:
            issues.append(
                _invalid(
                    f"{path}.operation_id",
                    "intake.operation_id",
                    f"{operation_id!r} is not '<declared resource>.<verb>'",
                )
            )
            continue
        if str((resource.get("access") or {}).get(verb) or "none") == "none":
            issues.append(
                _invalid(
                    f"{path}.operation_id",
                    "intake.operation_access_undeclared",
                    f"{operation_id} is exercised but access.{verb} declares 'none'; an operation is "
                    "declared before it is confirmed, exactly as an approval is given before it is used",
                )
            )
            continue
        try:
            record = operations_module.record_confirmation(
                contract, operation_id, entry.get("observation"), workflow=entry.get("workflow")
            )
        except operations_module.EvidenceError as error:
            issues.append(_invalid(f"{path}.observation", "intake.observation_invalid", str(error)))
            continue
        document["records"].append(record)
        # A read needs no confirmation (it establishes nothing), so it is declared
        # from the observation even when there is no effect to confirm. Every write
        # verb needs a confirmed record: that is rung 3.
        if verb != "read" and record.get("status") != operations_module.CONFIRMED:
            issues.append(
                _invalid(
                    f"{path}.observation",
                    "intake.observation_unconfirmed",
                    f"{operation_id} was not confirmed by its observation (status {record.get('status')}); "
                    "an unconfirmed write is not declared",
                )
            )
            continue
        capability = _capability_for(contract, resource_name, str(entry.get("capability_id") or ""))
        if capability is None:
            issues.append(
                _invalid(
                    f"{path}.capability_id",
                    "intake.capability_id",
                    f"capability {entry.get('capability_id')!r} is not declared for {resource_name!r}",
                )
            )
            continue
        capability["classification"] = "observed"
        capability["operation_ids"] = sorted(set(capability.get("operation_ids") or []) | {operation_id})
    return issues, document


# ---------------------------------------------------------------- the intake
def _write_decision_artifacts(inspection, audit_dir):
    """Record the decision for review even when no contract is drafted."""
    try:
        pipeline_artifacts.write_semantics(inspection.analysis, inspection.decision, audit_dir)
    except Exception:  # noqa: BLE001 - the audit trail is best effort; the result is not
        pass


def route_refusal(inspection, audit_dir):
    """The result for a decision this phase must not convert into a contract."""
    decision = inspection.decision
    state = decision.get("decision_state")
    if state == "needs_user_input":
        return result_codes.blocked(
            "blocked.needs_user_input",
            decision.get("blocking_reason")
            or "the decision needs owner input before any contract can be drafted",
            [
                result_codes.issue("$.decision.unresolved_requirements", "decision.unresolved", item)
                for item in decision.get("unresolved_requirements") or ()
            ],
            decision=decision,
            audit_dir=str(audit_dir),
            capabilities=[item.get("id") for item in inspection.analysis.get("capabilities") or ()],
            unknowns=[
                {
                    "scope": item.get("scope"),
                    "capability": item.get("capability"),
                    "conclusive": item.get("conclusive"),
                    "explanation": item.get("explanation"),
                }
                for item in inspection.analysis.get("unknown_ledger") or ()
            ],
        )
    return result_codes.refused(
        "refused.route_architecture_mismatch",
        f"architecture {decision.get('architecture')!r} is not full_stack; the static reconstruction "
        "route owns this run and no contract is drafted for it",
        decision=decision,
        audit_dir=str(audit_dir),
        route=decision.get("generation_route") or "",
    )


def draft(url=None, audit_dir=None, *, plan_path=None, approvals_path=None, facts=None, operations=None, log=None):
    """Draft, validate and expose a contract for one URL run. Never approves.

    ``facts`` is the owner-authored application shape (access modes, ownership,
    roles, workflows, added columns); ``operations`` are completed observations.
    Both are optional: without them the draft is the weakest contract the evidence
    supports, and a full-stack decision is reported as blocked on owner input.
    """
    audit_dir = Path(audit_dir or ".").resolve()
    audit_dir.mkdir(parents=True, exist_ok=True)
    emit = log or (lambda message: None)

    try:
        inspection = inspect(
            url,
            plan_path=plan_path,
            approvals_path=approvals_path,
            artifacts_dir=audit_dir,
            log=emit,
        )
    except IntakeError as error:
        code = {
            "inspection": "failed.inspection_or_plan",
            "plan": "failed.plan_invalid",
            "approvals": "blocked.approval_rejected",
            "analysis": "failed.analysis",
            "decision": "failed.decision",
        }.get(error.stage, "failed.analysis")
        status = "blocked" if code.startswith("blocked") else "failed"
        return Intake(
            result=result_codes.ContractResult(status, code, error.detail, details={"stage": error.stage}),
            audit_dir=audit_dir,
        )

    _write_decision_artifacts(inspection, audit_dir)
    emit(
        f"Decision: {inspection.decision.get('architecture')} / "
        f"{inspection.decision.get('decision_state')} (rule {inspection.decision.get('rule_id')})"
    )
    if inspection.decision.get("architecture") != "full_stack":
        return Intake(result=route_refusal(inspection, audit_dir), audit_dir=audit_dir, **vars(inspection))

    contract = draft_module.draft_contract(inspection.plan, inspection.analysis, classification_of(inspection))
    materialize_observed_resources(contract, inspection.plan, inspection.analysis, operations)
    issues = apply_facts(contract, facts)
    if not issues:
        issues, evidence = record_operations(contract, operations)
    else:
        evidence = operations_module.empty_document(contract)
    if not issues and not contract_module.contract_operations(contract):
        issues.append(
            _invalid(
                "$.facts.operations",
                "intake.no_operations",
                "a full-stack contract needs at least one confirmed operation; nothing was observed to "
                "work, so there is nothing writable to generate and no approval can be requested",
            )
        )
    if issues:
        return Intake(
            result=result_codes.refused(
                result_codes.SCHEMA_INVALID,
                "the drafted contract does not yet describe a generatable application",
                issues,
                audit_dir=str(audit_dir),
            ),
            audit_dir=audit_dir,
            contract=contract,
            evidence=evidence,
            **vars(inspection),
        )

    contract_module.write_contract(audit_dir, contract, contract_module.hashes_of(contract))
    operations_module.write_evidence(audit_dir, evidence)
    checked = lifecycle.validate(audit_dir)
    if not checked.ok:
        return Intake(result=checked, audit_dir=audit_dir, contract=contract, evidence=evidence, **vars(inspection))
    preview = lifecycle.render_preview(audit_dir)
    if not preview.ok:
        return Intake(result=preview, audit_dir=audit_dir, contract=contract, evidence=evidence, **vars(inspection))
    state, _detail = lifecycle.derive_state(audit_dir)
    requests = contract_module.read_json(audit_dir, contract_module.REQUESTS_FILE) or {}
    emit(f"Contract {contract['contract_id']} drafted at {state}; approval is required before generation.")
    return Intake(
        result=result_codes.ok(
            "the contract is validated and awaiting explicit approval",
            contract_id=contract["contract_id"],
            audit_dir=str(audit_dir),
            state=state,
            payload_sha256=contract_module.payload_hash(contract),
            operations=contract_module.contract_operations(contract),
            resources=[item["name"] for item in contract["resources"]],
            approval_requests=[item.get("type") for item in requests.get("requires_approval") or ()],
        ),
        audit_dir=audit_dir,
        contract=contract,
        evidence=evidence,
        state=state,
        requests=list(requests.get("requires_approval") or ()),
        **vars(inspection),
    )


__all__ = [
    "Inspection",
    "Intake",
    "IntakeError",
    "apply_facts",
    "classification_of",
    "draft",
    "inspect",
    "load_plan",
    "materialize_observed_resources",
    "record_operations",
    "route_refusal",
]
