"""Render a SemanticAnalysis and its ArchitectureDecision.

JSON is the artifact; Markdown is for a person reading the run. Both are
deterministic: no timestamps are generated here, so two runs over one plan
produce byte-identical files.
"""

import json
from pathlib import Path

from site_semantics import classify


def to_json(analysis):
    return json.dumps(analysis, indent=2, ensure_ascii=False, sort_keys=False) + "\n"


def decision_to_json(decision):
    return json.dumps(decision, indent=2, ensure_ascii=False, sort_keys=False) + "\n"


def _cell(value, limit=120):
    text = str(value if value is not None else "").replace("|", "\\|").replace("\n", " ")
    text = " ".join(text.split())
    return text[:limit] + ("…" if len(text) > limit else "")


def to_markdown(analysis):
    sufficiency = analysis.get("inspection_sufficiency") or {}
    provenance = analysis.get("provenance_summary") or {}
    source = analysis.get("source") or {}
    lines = [
        "# Semantic analysis",
        "",
        f"- Source: {source.get('url', '')}",
        f"- Plan: {source.get('plan_id', '')} ({source.get('plan_version', '')})",
        f"- Version: {analysis.get('semantics_version', '')} ({analysis.get('analyzer', '')})",
        f"- Findings: {provenance.get('findings', 0)} "
        f"({provenance.get('observed', 0)} observed, "
        f"{provenance.get('strongly_inferred', 0)} strongly inferred, "
        f"{provenance.get('essential_requirements', 0)} requirements, "
        f"{provenance.get('unsupported', 0)} unsupported)",
        "",
        "## Inspection sufficiency",
        "",
        f"- Status: **{sufficiency.get('status', '')}**",
        f"- Pages visited: {sufficiency.get('pages_visited', 0)}",
        f"- Destinations not inspected: {sufficiency.get('pages_skipped', 0)}",
        f"- Coverage: {sufficiency.get('coverage_ratio', 0)}",
        f"- Absence may be concluded: {'yes' if sufficiency.get('negative_conclusion_allowed') else 'no'}",
    ]
    for reason in sufficiency.get("reasons") or []:
        lines.append(f"- {reason}")
    lines += ["", "## Intent", ""]
    intent = analysis.get("intent") or {}
    for key in sorted(intent):
        lines.append(f"- {key}: {'yes' if intent[key] else 'no'}")
    if analysis.get("counters"):
        lines += ["", "### Counter-signals", ""]
        for counter in analysis["counters"]:
            lines.append(f"- {counter}")

    lines += ["", "## Entities", ""]
    entities = analysis.get("entities") or []
    if not entities:
        lines.append("None. No route family was supported by a second signal group.")
    else:
        lines += ["| Entity | Classification | Confidence | Groups | Fields |", "| --- | --- | --- | --- | --- |"]
        for entity in entities:
            lines.append(
                f"| {_cell(entity.get('name'))} | {entity.get('classification')} | {entity.get('confidence')} | "
                f"{_cell(', '.join(entity.get('signal_groups') or []))} | {len(entity.get('fields') or [])} |"
            )
        for entity in entities:
            lines.append("")
            lines.append(f"- **{entity.get('name')}** — {entity.get('explanation')}")

    lines += ["", "## Relationships", ""]
    relationships = analysis.get("relationships") or []
    if not relationships:
        lines.append("None.")
    else:
        lines += ["| Relationship | Classification | Weak | Explanation |", "| --- | --- | --- | --- |"]
        for relationship in relationships:
            lines.append(
                f"| {relationship.get('from_entity')} → {relationship.get('to_entity')} "
                f"({relationship.get('relation')}) | {relationship.get('classification')} | "
                f"{'yes' if relationship.get('weak') else 'no'} | {_cell(relationship.get('explanation'), 160)} |"
            )

    lines += ["", "## Capabilities", ""]
    capabilities = analysis.get("capabilities") or []
    if not capabilities:
        lines.append("None.")
    else:
        lines += ["| Capability | Kind | Classification | Confidence | Assumption |", "| --- | --- | --- | --- | --- |"]
        for capability in capabilities:
            lines.append(
                f"| {capability.get('id')} | {capability.get('kind')} | {capability.get('classification')} | "
                f"{capability.get('confidence')} | {_cell(capability.get('assumption_status') or '')} |"
            )
        lines += ["", "### Explanations", ""]
        for capability in capabilities:
            lines.append(f"- **{capability.get('id')}** — {capability.get('explanation')}")

    lines += ["", "## Workflows", ""]
    workflows = analysis.get("workflows") or []
    if not workflows:
        lines.append("None.")
    else:
        for workflow in workflows:
            lines.append(f"### {workflow.get('name')} ({workflow.get('status')})")
            lines.append("")
            for step in workflow.get("steps") or []:
                marker = "observed" if step.get("observed") else "not inspected"
                lines.append(f"{step.get('order')}. {step.get('kind')} `{step.get('route') or '—'}` — {marker}")
            lines.append("")
            lines.append(workflow.get("explanation", ""))
            lines.append("")

    lines += ["## Unknowns", ""]
    ledger = analysis.get("unknown_ledger") or []
    if not ledger:
        lines.append("None.")
    else:
        lines += ["| Scope | Capability | Conclusive | Explanation |", "| --- | --- | --- | --- |"]
        for entry in ledger:
            lines.append(
                f"| {_cell(entry.get('scope'))} | {_cell(entry.get('capability'))} | "
                f"{'yes' if entry.get('conclusive') else 'no'} | {_cell(entry.get('explanation'), 200)} |"
            )

    lines += ["", "## Methods", ""]
    for key, value in sorted((analysis.get("methods") or {}).items()):
        lines.append(f"- **{key}**: {value}")
    lines.append("")
    return "\n".join(lines)


def decision_to_markdown(decision):
    scope = decision.get("backend_scope") or {}
    lines = [
        "# Architecture decision",
        "",
        f"- Architecture: **{decision.get('architecture', '')}**",
        f"- State: **{decision.get('decision_state', '')}**",
        f"- Rule: {decision.get('rule_id', '')}",
        f"- Confidence: {decision.get('confidence', '')}",
        f"- Executable: {'yes' if decision.get('executable') else 'no'}",
        f"- Generation route: `{decision.get('generation_route') or 'none'}`",
        "",
        "## Rationale",
        "",
        decision.get("rationale", "") or "(none recorded)",
    ]
    if decision.get("blocking_reason"):
        lines += ["", "## Blocked", "", decision["blocking_reason"]]
    if decision.get("generation_conditions"):
        lines += ["", "## Generation conditions", ""]
        for condition in decision["generation_conditions"]:
            lines.append(f"- {condition}")
    lines += ["", "## Required capabilities", ""]
    if decision.get("required_capabilities"):
        for capability_id in decision["required_capabilities"]:
            lines.append(f"- {capability_id}")
    else:
        lines.append("None.")
    lines += ["", "## Backend scope", ""]
    if scope.get("resources"):
        lines.append("- Resources: " + ", ".join(scope["resources"]))
        lines.append("- Write operations: " + ", ".join(scope.get("write_operations") or []))
    else:
        lines.append("- No backend scope.")
    if scope.get("explicitly_excluded"):
        lines.append("- Explicitly excluded:")
        for item in scope["explicitly_excluded"]:
            lines.append(f"  - {item}")
    lines += ["", "## Assumptions", ""]
    if decision.get("assumptions"):
        for assumption_id in decision["assumptions"]:
            lines.append(f"- {assumption_id}")
    else:
        lines.append("None approved.")
    lines += ["", "## Reversal conditions", ""]
    for condition in decision.get("reversal_conditions") or []:
        lines.append(f"- {condition}")
    lines.append("")
    return "\n".join(lines)


def write_artifacts(analysis, decision, out_dir):
    """Write ``semantics.json``/``.md`` and ``decision.json``/``.md``."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    written = {}
    for name, content in (
        ("semantics.json", to_json(analysis)),
        ("semantics.md", to_markdown(analysis)),
        ("decision.json", decision_to_json(decision)),
        ("decision.md", decision_to_markdown(decision)),
    ):
        path = target / name
        path.write_text(content, encoding="utf-8")
        written[name] = path
    return written


def provenance_lines(analysis):
    """The one-line provenance summary used by CLI output."""
    provenance = analysis.get("provenance_summary") or {}
    return (
        f"{provenance.get('findings', 0)} finding(s), "
        f"{provenance.get('evidence_citations', 0)} evidence citation(s), "
        f"{provenance.get('unknowns', 0)} unknown(s) "
        f"({provenance.get('conclusive_absences', 0)} conclusive)"
    )


def classification_counts(analysis):
    counts = {name: 0 for name in classify.CLASSIFICATIONS}
    for group in ("entities", "relationships", "capabilities", "workflows"):
        for item in analysis.get(group) or []:
            if item.get("classification") in counts:
                counts[item["classification"]] += 1
    return counts
