"""Draft an ``ApplicationContract`` from a plan and the semantic analysis.

The draft is deliberately *weak*. It records what the evidence supports and
nothing more, so that every stronger claim has to be made — and approved — in a
later stage:

* **no operations.** ``capability.operation_ids`` is always empty. A form, a
  button, a card and a route are affordances; an operation exists only when the
  behaviour was exercised (rung 3 of the ladder) and an owner approved it (rung 4).
  This is the same boundary ``website_plan.adapter._write_evidence`` enforces for
  the static pipeline, restated for the contract.
* **no access.** Every resource declares ``{"read": "none", "write": "none"}``.
  An absent key would be a defect (``blocked.missing_access_model``), while
  ``none`` is a declaration that permits nothing — the only fail-closed default
  available before the access model is decided. Choosing a real mode is a product
  decision with its own approval (``authentication``/``ownership``), deferred to
  the access-model phase and recorded in the report as D14.
* **no relationships, roles, workflows or integrations.** Semantic candidates are
  candidates; a relationship inferred from a table header is not a foreign key.
  What the analysis could not establish goes into ``unknowns`` instead.
* **no field whose provenance is unknown.** A plan field listed in
  ``fields_without_evidence`` cannot become a column, so the draft omits it and
  records the omission as an unknown. Dropping a field narrows the plan, which the
  conflict check permits.
"""

import re

from fullstack import contract as contract_module

# Semantic analysis spells its classifications in upper case; the contract's
# vocabulary is lower case. The mapping is explicit so an unmapped value fails
# loudly instead of silently becoming "unknown".
ENTITY_STATE_OF = {
    "OBSERVED": "observed",
    "STRONGLY_INFERRED": "strongly_inferred",
    "ESSENTIAL_REQUIREMENT": "required_unspecified",
    "UNKNOWN_UNSUPPORTED": "unknown",
}

CAPABILITY_CLASS_OF = {
    "OBSERVED": "observed",
    "STRONGLY_INFERRED": "strongly_inferred",
    "ESSENTIAL_REQUIREMENT": "essential_product_requirement",
    "UNKNOWN_UNSUPPORTED": "unknown_unsupported",
}

# A plan's resource evidence uses the inspection basis vocabulary
# (observed/inferred/unknown); the contract's field provenance uses the same three
# words, while a resource's state uses the entity-state vocabulary.
FIELD_BASIS_OF_PLAN = {"observed": "observed", "inferred": "inferred", "unknown": "unknown"}

ENTITY_STATE_OF_PLAN = {
    "observed": "observed",
    "inferred": "strongly_inferred",
    "unknown": "unknown",
}

REFERENCE_PHASE = "B2.3.3"


def snake(value):
    """A usable snake_case name, or ``''`` when nothing usable is left."""
    text = re.sub(r"[^a-z0-9]+", "_", str(value or "").lower()).strip("_")
    text = re.sub(r"_{2,}", "_", text)
    if not text or not text[0].isalpha():
        return ""
    return text[:40]


def _resource_provenance(plan, analysis, name):
    evidence = dict((plan.get("resource_evidence") or {}).get(name) or {})
    entity = {
        str(item.get("name")): item
        for item in analysis.get("entities") or ()
        if isinstance(item, dict) and item.get("name")
    }.get(name) or {}
    classification = str(entity.get("classification") or "").upper()
    state = ENTITY_STATE_OF.get(classification)
    if state is None:
        state = ENTITY_STATE_OF_PLAN.get(str(evidence.get("basis") or "unknown"), "unknown")
    pages = [str(item) for item in evidence.get("source_pages") or () if isinstance(item, str)]
    return {
        "entity_state": state,
        "evidence": pages,
        "assumption_ids": [],
    }


def _field_provenance(plan, name, field_name):
    evidence = (plan.get("resource_evidence") or {}).get(name) or {}
    without = {str(item) for item in evidence.get("fields_without_evidence") or ()}
    if field_name in without:
        return None
    pages = [str(item) for item in evidence.get("source_pages") or () if isinstance(item, str)]
    basis = FIELD_BASIS_OF_PLAN.get(str(evidence.get("basis") or "unknown"), "unknown")
    if basis == "observed":
        if not pages:
            return None
        return {"basis": "observed", "evidence": pages}
    if basis == "unknown":
        return None
    confidence = evidence.get("confidence")
    if not isinstance(confidence, (int, float)):
        confidence = 0.5
    return {
        "basis": "inferred",
        "confidence": round(float(confidence), 4),
        "note": "projected from the plan's resource evidence; the plan carries no per-field basis",
    }


def _capabilities(plan, analysis, resource_names):
    """Capabilities that name a declared resource. Ops are never derived here."""
    found = []
    for item in analysis.get("capabilities") or ():
        if not isinstance(item, dict):
            continue
        permitted = [
            str(name)
            for name in item.get("permitted_resources") or ()
            if isinstance(name, str) and name in resource_names
        ]
        if not permitted:
            continue
        classification = CAPABILITY_CLASS_OF.get(str(item.get("classification") or "").upper())
        if classification is None:
            continue
        found.append(
            {
                "id": str(item.get("id") or ""),
                "classification": classification,
                "assumption_id": str(item.get("assumption_id") or ""),
                "resources": sorted(permitted),
                "operation_ids": [],
            }
        )
    return sorted(found, key=lambda item: item["id"])


def _unknowns(analysis, omitted_fields):
    found = []
    for item in analysis.get("unknown_ledger") or ():
        if not isinstance(item, dict):
            continue
        found.append(
            {
                "scope": str(item.get("scope") or ""),
                "capability": str(item.get("capability") or ""),
                "conclusive": bool(item.get("conclusive")),
                "explanation": str(item.get("explanation") or ""),
            }
        )
    for resource_name, field_name in omitted_fields:
        found.append(
            {
                "scope": "field",
                "capability": "",
                "conclusive": False,
                "explanation": (
                    f"field {field_name!r} of resource {resource_name!r} carries no evidence, so the "
                    "contract omits it rather than generating a column nothing supports"
                ),
            }
        )
    return found


def draft_contract(plan, analysis, classification):
    """Build a draft contract. ``classification`` is a decision, not a derivation."""
    if not isinstance(plan, dict) or not isinstance(analysis, dict):
        raise TypeError("draft_contract needs a plan and an analysis")
    if not isinstance(classification, dict):
        raise TypeError("draft_contract needs an explicit classification")

    plan_resources = [item for item in plan.get("resources") or () if isinstance(item, dict)]
    resource_names = [str(item.get("name")) for item in plan_resources if item.get("name")]
    capabilities = _capabilities(plan, analysis, set(resource_names))

    resources = []
    omitted = []
    for item in plan_resources:
        name = str(item.get("name") or "")
        if not name:
            continue
        fields = []
        for field in item.get("fields") or ():
            if not isinstance(field, dict):
                continue
            field_name = str(field.get("name") or "")
            provenance = _field_provenance(plan, name, field_name)
            if provenance is None:
                omitted.append((name, field_name))
                continue
            fields.append(
                {
                    "name": field_name,
                    "type": str(field.get("type") or ""),
                    "required": bool(field.get("required")),
                    "provenance": provenance,
                }
            )
        if not fields:
            # A resource with no supportable field is not a resource yet.
            omitted.extend((name, "(all fields)") for _ in (0,))
            continue
        owned = [capability for capability in capabilities if name in capability["resources"]]
        resources.append(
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
                "access": {
                    "read": "none",
                    "create": "none",
                    "update": "none",
                    "delete": "none",
                    "transition": "none",
                },
                "sensitivity": {},
                "capabilities": owned,
                "provenance": _resource_provenance(plan, analysis, name),
            }
        )

    source = plan.get("source") or {}
    semantic_source = analysis.get("source") or {}
    project_name = str(semantic_source.get("project_name") or source.get("project_name") or "")
    apps = sorted({resource["app"] for resource in resources}) or ["core"]

    document = {
        "contract_version": contract_module.CONTRACT_VERSION,
        "contract_id": "app-" + contract_module.plan_hash(plan)[:12],
        "created_by_phase": REFERENCE_PHASE,
        "identity": {
            "plan_id": str(source.get("plan_id") or ""),
            "plan_sha256": contract_module.plan_hash(plan),
            "reconstruction_id": str(source.get("reconstruction_id") or ""),
            "project_name": project_name,
            "source_url": str(source.get("url") or ""),
            "origin": str(source.get("origin") or ""),
        },
        "classification": {
            "class": classification.get("class"),
            "architecture": classification.get("architecture", "full_stack"),
            "basis": classification.get("basis"),
            "evidence": list(classification.get("evidence") or []),
            "confidence": classification.get("confidence"),
        },
        "project": {
            "django_project": snake(project_name) or "app",
            "apps": apps,
            "settings_profile": "base",
        },
        "resources": resources,
        "workflows": [],
        "roles": [],
        "invariants": [],
        "provenance": {
            "evidence_index": dict(analysis.get("evidence_index") or {}),
            "assumption_ledger": dict(analysis.get("assumptions") or {}),
        },
        "unknowns": _unknowns(analysis, omitted),
        "integration": {"external_services": []},
    }
    return document
