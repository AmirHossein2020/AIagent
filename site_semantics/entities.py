"""Entity and relationship candidates, projected from the shared inference.

Entity inference lives in :mod:`site_spec.hypotheses` and :mod:`site_spec.inference`,
because Phase 3 and the semantic analyser must recognise the same family, the same
listing and the same authoring controls. This module does not re-implement any of
that: it adapts the plan into the neutral page bundle, asks the shared inference
for candidates, and then translates each candidate into this analyser's shape --
evidence-index references instead of raw citations, and the four public
classifications.

Two rules are preserved from the analyser's own contract:

* a candidate that only one independent signal group supports stays
  ``UNKNOWN_UNSUPPORTED`` and is marked ``weak_candidate``;
* ``write_evidence`` records the authoring **affordance** the inspection saw, not a
  granted operation. Nothing here claims a server accepted anything: the
  architecture decision is a separate, approval-bound step.
"""

from core.domain import NAME_RE, RESERVED_FIELD_NAMES, SCALAR_TYPES
from site_semantics import classify
from site_spec import hypotheses, inference


def route_families(plan):
    """Plan pages grouped by route family, using the shared family rule.

    Kept as a function on this module because the capability detectors read the
    same families; the prefix rule itself lives in ``site_spec.hypotheses``.
    """
    return hypotheses.route_families(classify.pages(plan))


def _plan_pages(plan):
    """The plan's pages, reduced to the fields inference may read."""
    pages = []
    for page in classify.pages(plan):
        pages.append(
            {
                "id": str(page.get("id") or ""),
                "route": str(page.get("route") or ""),
                "url": str(page.get("url") or ""),
                "forms": [form for form in page.get("forms") or [] if isinstance(form, dict)],
                "collections": [
                    collection for collection in page.get("collections") or [] if isinstance(collection, dict)
                ],
            }
        )
    return pages


def _plan_navigation(plan):
    """Navigation entries that resolve to a declared page, deterministically."""
    routes = {
        str(page.get("id")): str(page.get("route") or "")
        for page in classify.pages(plan)
        if page.get("id")
    }
    navigation = plan.get("navigation") or {}
    items = []
    for menu in ("primary", "footer"):
        for item in navigation.get(menu) or []:
            if not isinstance(item, dict):
                continue
            page_id = str(item.get("page_id") or "")
            if page_id not in routes:
                continue
            items.append(
                {
                    "label": str(item.get("label") or ""),
                    "target": str(item.get("target") or ""),
                    "route": str(item.get("route") or routes[page_id]),
                    "page_id": page_id,
                    "resolved": bool(item.get("resolved")),
                }
            )
    return items


def _to_analysis(candidate, index):
    """One shared candidate, translated into the analysis artifact's shape."""
    hits = [
        classify.structural_hit(
            index,
            signal["signal"],
            signal["ref_kind"],
            signal["ref"],
            signal["page_id"],
            matched=signal["matched"],
            excerpt=signal["excerpt"],
        )
        for signal in candidate.get("signals") or []
        if signal.get("page_id")
    ]
    verdict = classify.evaluate(hits)
    classification = verdict["classification"]
    confidence = verdict["confidence"]
    explanation = verdict["explanation"]
    if not candidate.get("supported"):
        classification = classify.UNKNOWN_UNSUPPORTED
        confidence = classify.CONFIDENCE_UNKNOWN
        explanation += "; a route family alone is a weak entity candidate, not an entity"

    fields = [
        {
            "name": field["name"],
            "type": field["type"],
            "required": bool(field.get("required")),
            "observed_on": str(field.get("observed_on") or ""),
            "control_type": str(field.get("control_type") or ""),
        }
        for field in candidate.get("fields") or []
    ]
    return {
        "id": candidate["id"],
        "name": candidate["name"],
        "kind": "entity_candidate",
        "classification": classification,
        "basis": classify.BASIS_OF[classification],
        "confidence": confidence,
        "signal_groups": verdict["signal_groups"],
        "page_ids": list(candidate.get("page_ids") or []),
        "routes": list(candidate.get("routes") or []),
        "prefix": candidate.get("prefix", ""),
        "fields": fields,
        "unmapped_fields": [dict(entry) for entry in candidate.get("unmapped_fields") or []],
        # The affordance the inspection recorded, and the operation it is not.
        "write_affordance": dict(candidate.get("write_affordance") or {}),
        # Kept as this analyser has always published it: an observed authoring
        # control on a page of the family. It is evidence, never permission --
        # the architecture decision still requires the gate's own rules.
        "write_evidence": {
            "create": bool(fields),
            "edit": False,
            "delete": False,
        },
        "evidence": verdict["evidence"],
        "signals": [dict(entry) for entry in verdict["signals"]],
        "explanation": explanation,
        "weak_candidate": classification == classify.UNKNOWN_UNSUPPORTED,
    }


def detect(plan, index):
    """Entity candidates plus the relationships between them."""
    candidates = inference.candidates(_plan_pages(plan), _plan_navigation(plan))
    entities = [_to_analysis(candidate, index) for candidate in candidates]

    relationships = []
    by_prefix = {entity["prefix"]: entity for entity in entities if entity.get("prefix")}
    for prefix, entity in sorted(by_prefix.items()):
        for other_prefix, other in sorted(by_prefix.items()):
            if other_prefix == prefix:
                continue
            if other_prefix.startswith(prefix + "/"):
                relationships.append(_relationship(entity, other, prefix, other_prefix, index))
    return entities, sorted(relationships, key=lambda item: item["id"])


def _relationship(parent, child, parent_prefix, child_prefix, index, kind="many_to_one"):
    """A relationship, weak unless something other than the route agrees."""
    page_id = (child.get("page_ids") or [""])[0]
    route = (child.get("routes") or [""])[0]
    reference = index.add(
        "link",
        route or child_prefix,
        page_id,
        excerpt=child_prefix,
        signal="S_PRODUCT_DETAIL_FAMILY",
        group="nested_routes",
    )
    groups = ["nested_routes"]
    if child.get("classification") == classify.STRONGLY_INFERRED:
        groups.append("entity_inference")
    classification = (
        classify.STRONGLY_INFERRED if len(groups) >= 2 else classify.UNKNOWN_UNSUPPORTED
    )
    return {
        "id": f"rel.{child['name']}.{parent['name']}",
        "kind": "relationship_candidate",
        "from_entity": child["name"],
        "to_entity": parent["name"],
        "relation": kind,
        "classification": classification,
        "basis": classify.BASIS_OF[classification],
        "confidence": 0.55 if classification == classify.STRONGLY_INFERRED else 0.0,
        "signal_groups": groups,
        "weak": classification == classify.UNKNOWN_UNSUPPORTED,
        "evidence": [reference],
        "explanation": (
            f"{child_prefix!r} nests under {parent_prefix!r}, so one {child['name']} plausibly "
            f"belongs to one {parent['name']}"
            + (
                "; this rests on route nesting and the child's own inference, so it is a weak candidate"
                if classification == classify.UNKNOWN_UNSUPPORTED
                else ""
            )
        ),
    }


def field_problems(entity, path="$.entities[0]"):
    """Validate entity fields against the project's resource contract."""
    problems = []
    names = set()
    for position, field in enumerate(entity.get("fields") or []):
        field_path = f"{path}.fields[{position}]"
        if not isinstance(field, dict):
            problems.append((field_path, "an entity field must be an object"))
            continue
        name = str(field.get("name") or "")
        if not NAME_RE.match(name):
            problems.append((f"{field_path}.name", f"{name!r} is not a usable resource field name"))
        if name in RESERVED_FIELD_NAMES:
            problems.append((f"{field_path}.name", f"{name!r} is reserved by the resource contract"))
        if name in names:
            problems.append((f"{field_path}.name", f"field {name!r} is declared twice"))
        names.add(name)
        field_type = str(field.get("type") or "")
        if field_type not in SCALAR_TYPES:
            problems.append(
                (f"{field_path}.type", f"type {field_type!r} is not a supported field type")
            )
    return problems
