"""Persist a WebsitePlan as JSON, a human summary, and its validation report.

The Markdown is a *summary of the plan*, never a second source of truth: every
number in it is read from the plan, and anything the plan does not know is printed
as unknown rather than left out. Phase 3's artifacts stay untouched -- these files
live next to them and cite them.
"""

import json
from pathlib import Path

from website_plan.planner import INVARIANTS, pipeline_readiness
from website_plan.validator import validate_plan


def to_json(plan):
    return json.dumps(plan, indent=2, ensure_ascii=False)


def _cell(value):
    text = " ".join(str(value if value is not None else "").split())
    return text.replace("|", "\\|")


def _table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(_cell(cell) for cell in row) + " |")
    return "\n".join(lines)


def _fact(entry):
    """``value`` plus how it is known, in one line."""
    if not isinstance(entry, dict):
        return str(entry or "")
    value = entry.get("value", "")
    basis = entry.get("basis", "")
    confidence = entry.get("confidence")
    suffix = f" _(inferred, confidence {confidence})_" if basis == "inferred" and confidence is not None else f" _{basis}_"
    note = entry.get("note")
    return f"{value or '(none)'}{suffix}" + (f" — {note}" if note else "")


def to_markdown(plan, report=None, spec_path=""):
    if report is None:
        report = validate_plan(plan)
    source = plan.get("source") or {}
    project = plan.get("project") or {}
    pages = plan.get("pages") or []
    navigation = plan.get("navigation") or {}
    capabilities = plan.get("capabilities") or {}
    readiness = pipeline_readiness(plan)

    out = [
        f"# Website plan: {project.get('name') or source.get('origin', '')}",
        "",
        f"- source: `{source.get('url', '')}`  ·  origin: `{source.get('origin', '')}`",
        f"- reconstruction id: `{source.get('reconstruction_id', '')}`  ·  plan id: `{source.get('plan_id', '')}`"
        f"  ·  plan_version: {plan.get('plan_version', '')}",
        f"- built from specification: `{spec_path or ', '.join(source.get('inspection_artifacts') or [])}`",
        f"- project type: **{project.get('project_type', '')}** — {_fact(project.get('type_basis'))}",
        f"- pages: {len(pages)}  ·  routes: {len(plan.get('routes') or [])}  ·  resources: "
        f"{len(plan.get('resources') or [])}  ·  forms: {len([f for page in pages for f in page.get('forms') or []])}",
        f"- validation: {'valid' if report.ok else 'INVALID'} "
        f"({len(report.errors)} error(s), {len(report.warnings)} warning(s))",
        f"- current pipeline can consume this plan: **{'yes' if readiness['ready'] else 'no'}**"
        + ("" if readiness["ready"] else " — " + "; ".join(readiness["reasons"])),
        "",
        "## Project",
        "",
        f"- title: {_fact(project.get('title'))}",
        f"- purpose: {_fact(project.get('purpose'))}",
        f"- language: {_fact(project.get('language'))}",
        f"- audience: {_fact(project.get('audience'))}",
        "",
        "## Page inventory",
        "",
    ]

    out.append(
        _table(
            ["id", "route", "title", "purpose", "parent", "sections", "forms", "components"],
            [
                [
                    f"`{page.get('id')}`",
                    f"`{page.get('route')}`",
                    (page.get("title") or {}).get("value", ""),
                    f"{(page.get('purpose') or {}).get('value', '')} ({(page.get('purpose') or {}).get('basis', '')})",
                    page.get("parent_id") or "—",
                    len(page.get("sections") or []),
                    len(page.get("forms") or []),
                    len(page.get("components") or []),
                ]
                for page in pages
            ],
        )
    )

    out += ["", "## Navigation", ""]
    for menu in ("primary", "footer"):
        items = navigation.get(menu) or []
        out.append(f"- {menu}: {len(items)} destination(s)")
        for item in items[:10]:
            if item.get("resolved"):
                target = f"`{item.get('route')}` -> `{item.get('page_id')}`"
            elif item.get("route"):
                target = f"`{item.get('route')}` -> unresolved"
            else:
                target = f"`{item.get('target')}` (external or not a page)"
            out.append(f"  - {item.get('label') or '(unlabelled)'}: {target}")
    unresolved = navigation.get("unresolved") or []
    external = navigation.get("external") or []
    out.append(f"- unresolved in-site destinations: {len([item for item in unresolved if item.get('route')])}")
    out.append(f"- external destinations (never fetched): {len(external)}")

    out += ["", "## Resources", ""]
    resources = plan.get("resources") or []
    if resources:
        out.append(_table(
            ["resource", "api path", "fields", "basis", "surfaces"],
            [
                [
                    resource.get("name", ""),
                    resource.get("api_path", ""),
                    ", ".join(f"{field['name']}:{field['type']}" for field in resource.get("fields") or []),
                    (plan.get("resource_evidence", {}).get(resource.get("name", "")) or {}).get("basis", ""),
                    "; ".join((plan.get("resource_evidence", {}).get(resource.get("name", "")) or {}).get("evidence_surfaces") or []),
                ]
                for resource in resources
            ],
        ))
    else:
        out.append(
            "None. The specification declares no data surface with write evidence, so every page is "
            "treated as content rather than a CRUD resource."
        )
    if plan.get("unmapped_entities"):
        out += ["", "Entities deliberately not turned into resources:"]
        for name, reason in sorted(plan["unmapped_entities"].items()):
            out.append(f"  - `{name}`: {reason.get('reason', '')}")

    out += ["", "## Forms and interactions", ""]
    forms = [(page.get("id"), form) for page in pages for form in page.get("forms") or []]
    out.append(f"- forms observed: {len(forms)} (submission: unobserved for every one)")
    for page_id, form in forms[:8]:
        out.append(
            f"  - `{page_id}` {form.get('method')} {form.get('action')} — "
            f"{form.get('control_count')} control(s)"
        )
    for item in plan.get("unobserved_behaviour") or []:
        out.append(f"- unobserved: {item}")

    out += ["", "## What the current pipeline can do with this plan", ""]
    out.append(f"- ready: {'yes' if readiness['ready'] else 'no'}")
    for reason in readiness["reasons"]:
        out.append(f"  - {reason}")
    for item in readiness["required_in_phase5"]:
        out.append(f"- required in Phase 5: {item}")

    out += ["", "## Unknowns recorded by the plan", ""]
    unknowns = plan.get("unknowns") or []
    out.append(f"- {len(unknowns)} entr(y/ies); first 20:")
    for unknown in unknowns[:20]:
        out.append(f"  - [{unknown.get('reason')}] `{unknown.get('scope')}` — {unknown.get('impact')}")

    if report.issues:
        out += ["", "## Validation", ""]
        out.append(
            _table(
                ["severity", "code", "path", "message"],
                [
                    [issue.severity, issue.code, f"`{issue.path}`", issue.message]
                    for issue in report.sorted_issues()[:40]
                ],
            )
        )

    out += ["", "## Invariants", ""]
    for code, statement, validator_code in INVARIANTS:
        out.append(f"- `{code}` ({validator_code}): {statement}")
    out.append("")
    return "\n".join(out)


def write_artifacts(plan, report, out_dir, spec_path=""):
    """Write website_plan.json, website_plan.md and plan_validation.json."""
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    plan_path = directory / "website_plan.json"
    summary_path = directory / "website_plan.md"
    validation_path = directory / "plan_validation.json"
    plan_path.write_text(to_json(plan) + "\n", encoding="utf-8")
    summary_path.write_text(to_markdown(plan, report, spec_path=spec_path) + "\n", encoding="utf-8")
    validation_path.write_text(
        json.dumps(report.to_dict(plan), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return str(plan_path), str(summary_path), str(validation_path)
