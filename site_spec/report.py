"""Persist and describe a WebsiteSpec.

Three artifacts per build: the machine-readable specification, a human summary, and
the validator's structured report. Nothing here rewrites the specification or the
inspection it came from -- the summary is derived, never a source of truth.
"""

import json
from collections import Counter
from pathlib import Path


def to_json(spec):
    return json.dumps(spec, indent=2, ensure_ascii=False)


def _fact_line(label, item):
    if not isinstance(item, dict):
        return f"- **{label}**: {item!r}"
    basis = item.get("basis", "?")
    value = item.get("value", "")
    if isinstance(value, (list, dict)):
        value = json.dumps(value, ensure_ascii=False)
    suffix = f" _(inferred, confidence {item.get('confidence')})_" if basis == "inferred" else ""
    if basis == "unknown":
        suffix = f" _(unknown: {item.get('note', 'not measured')})_"
    note = item.get("note")
    if note and basis != "unknown":
        suffix += f" — {note}"
    return f"- **{label}**: {value}{suffix}"


def _short(value, limit):
    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0] or text[:limit]
    return cut + "…"


def _cell(value):
    """A table cell that cannot break the table.

    Page titles really do contain pipes ("Our Community | Python.org"), and a raw
    pipe ends the cell, silently shifting every later column of that row.
    """
    text = " ".join(str(value if value is not None else "").split())
    return text.replace("|", "\\|")


def _table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(_cell(cell) for cell in row) + " |")
    return "\n".join(lines)


def to_markdown(spec, validation=None, inspection_path=""):
    source = spec.get("source") or {}
    identity = spec.get("identity") or {}
    pages = spec.get("pages") or []
    provenance = spec.get("provenance_summary") or {}
    out = []

    out.append(f"# Website specification: {identity.get('title', {}).get('value') or source.get('origin', '')}")
    out.append("")
    out.append(f"- source: `{source.get('url', '')}`")
    out.append(f"- entry: `{source.get('final_url', '')}`  ·  origin: `{source.get('origin', '')}`")
    out.append(f"- reconstruction id: `{spec.get('reconstruction_id', '')}`  ·  spec_version: {spec.get('spec_version')}")
    out.append(f"- built from inspection: `{inspection_path or source.get('inspection_version', 'inspection.json')}`")
    out.append(f"- inspected: {source.get('fetched_at', '')} → {source.get('finished_at', '')} ({source.get('duration_seconds')} s)")
    out.append(
        f"- pages: {len(pages)}  ·  components: {len(spec.get('components') or [])}  ·  "
        f"facts: {provenance.get('observed_fields', 0)} observed / {provenance.get('inferred_fields', 0)} inferred / "
        f"{provenance.get('unknown_fields', 0)} unknown  ·  evidence per observed claim: {provenance.get('evidence_ratio')}"
    )
    if validation is not None:
        state = "valid" if validation.ok else f"INVALID ({len(validation.errors)} error(s))"
        out.append(f"- validation: {state}, {len(validation.warnings)} warning(s)")

    out.append("")
    out.append("## Identity")
    out.append("")
    for key in ("title", "purpose", "audience", "language"):
        out.append(_fact_line(key, identity.get(key)))

    out.append("")
    out.append("## Coverage and limitations")
    limits = spec.get("limits") or {}
    coverage = (spec.get("analysis") or {}).get("coverage") or {}
    out.append(
        f"- pages inspected {coverage.get('pages_inspected', 0)}, failed {coverage.get('pages_failed', 0)}, "
        f"skipped {coverage.get('pages_skipped', 0)}, blocked requests {coverage.get('blocked_requests', 0)}"
    )
    out.append(
        f"- limits: pages<={limits.get('max_pages')}, depth<={limits.get('max_depth')}, "
        f"deadline {limits.get('deadline_seconds')} s  ·  hits: {', '.join(limits.get('limits_hit') or []) or 'none'}"
    )
    gaps = [gap for gap in spec.get("gaps") or [] if isinstance(gap, dict)]
    if gaps:
        counts = Counter(gap.get("reason", "?") for gap in gaps)
        out.append("- gaps by reason: " + ", ".join(f"{reason}×{count}" for reason, count in sorted(counts.items())))

    out.append("")
    out.append("## Page inventory")
    out.append("")
    rows = []
    for page in pages:
        rows.append(
            [
                f"`{page.get('id')}`",
                page.get("depth"),
                f"`{page.get('route')}`",
                _short((page.get("title") or {}).get("value", ""), 38),
                page.get("parent_id") or "—",
                len(page.get("sections") or []),
                len(page.get("forms") or []),
                len(page.get("components") or []),
            ]
        )
    out.append(_table(["id", "depth", "route", "title", "parent", "sections", "forms", "components"], rows))

    for page in pages:
        out.append("")
        out.append(f"### `{page.get('id')}` — {page.get('url')}")
        out.append("")
        out.append(_fact_line("purpose", page.get("purpose")))
        out.append(_fact_line("layout", page.get("layout")))
        out.append(f"- depth {page.get('depth')}  ·  status {page.get('status')}  ·  parent {page.get('parent_id') or '—'}")
        for section in (page.get("sections") or [])[:8]:
            role = (section.get("role") or {}).get("value", "")
            component = f" → `{section['component_id']}`" if section.get("component_id") else ""
            out.append(
                f"  - section {section.get('index')} `{section.get('tag')}` role={role} "
                f"text={section.get('text_length')} links={section.get('link_count')}{component}"
                + (f" heading={section.get('heading')!r}" if section.get("heading") else "")
            )
        for form in page.get("forms") or []:
            fields = ", ".join(
                f"{control.get('tag')}[{control.get('type') or '-'}]"
                f"{(control.get('name') or '') and '=' + control['name']}"
                f"{'*' if control.get('required') else ''}"
                for control in (form.get("controls") or [])[:8]
            )
            out.append(
                f"- form `{form.get('method')} {form.get('action') or '(no action)'}` "
                f"({form.get('control_count')} controls): {fields}"
            )
        for collection in (page.get("collections") or [])[:3]:
            if collection.get("kind") == "table":
                out.append(
                    f"- table rows={collection.get('row_count')} columns={collection.get('columns')}"
                )
            else:
                out.append(
                    f"- {collection.get('kind')} items={collection.get('item_count')} shape={collection.get('item_shape')}"
                )
        if page.get("screenshot"):
            out.append(f"- screenshot: `{page['screenshot']}`")

    components = spec.get("components") or []
    if components:
        out.append("")
        out.append("## Components")
        out.append("")
        rows = []
        for component in components:
            grouping = component.get("grouping") or {}
            detail = (
                f"{component.get('link_count')} links"
                if component.get("link_count")
                else ", ".join((component.get("anatomy") or {}).get("child_kinds") or []) or "—"
            )
            rows.append(
                [
                    f"`{component.get('id')}`",
                    component.get("kind"),
                    len(component.get("appears_on") or []),
                    ", ".join(f"`{page_id}`" for page_id in (component.get("appears_on") or [])[:6]),
                    grouping.get("value", "—"),
                    detail,
                ]
            )
        out.append(_table(["id", "kind", "pages", "appears on", "grouping", "shape"], rows))

    design = spec.get("design") or {}
    out.append("")
    out.append("## Design system")
    out.append("")
    for role, item in (design.get("palette_roles") or {}).items():
        out.append(_fact_line(role, item))
    palette = design.get("palette_raw") or []
    if palette:
        out.append("")
        out.append(
            _table(
                ["colour", "uses", "pages"],
                [
                    [entry.get("value"), entry.get("uses"), entry.get("page_count")]
                    for entry in palette[:12]
                ],
            )
        )
        out.append("")
        out.append(
            f"- shared colours (≥ half the pages): {', '.join(design.get('shared_colours') or []) or 'none'}"
        )
        out.append(f"- page-specific colours: {len(design.get('page_specific_colours') or [])}")
    fonts = design.get("font_stacks") or []
    if fonts:
        out.append("")
        out.append(
            _table(
                ["font stack", "uses", "pages"],
                [[entry.get("value"), entry.get("uses"), entry.get("page_count")] for entry in fonts[:6]],
            )
        )
    scale = design.get("type_scale") or []
    if scale:
        out.append("")
        out.append(
            _table(
                ["role", "size", "weight", "family"],
                [
                    [entry.get("role"), entry.get("size"), entry.get("weight"), (entry.get("family") or "")[:40]]
                    for entry in scale
                ],
            )
        )
    if design.get("radii"):
        out.append("")
        out.append("- radii: " + ", ".join(f"{entry['value']}×{entry['uses']}" for entry in design["radii"][:6]))
    out.append(_fact_line("breakpoints", design.get("breakpoints")))
    out.append(_fact_line("dark mode", design.get("dark_mode")))

    assets = spec.get("assets") or {}
    out.append("")
    out.append("## Assets (references only)")
    out.append("")
    out.append(
        f"- images {len(assets.get('images') or [])}, stylesheets {len(assets.get('stylesheets') or [])}, "
        f"icons {len(assets.get('icons') or [])}, font files {len(assets.get('fonts') or [])}, "
        f"font families {len(assets.get('font_families') or [])}"
    )
    for entry in (assets.get("images") or [])[:6]:
        alt = entry.get("alt") or ""
        out.append(f"  - `{entry.get('url')}` alt={alt!r} pages={len(entry.get('source_pages') or [])}")

    interactions = spec.get("interactions") or {}
    out.append("")
    out.append("## Interactions")
    out.append("")
    counts = interactions.get("counts") or {}
    out.append(
        f"- forms {len(interactions.get('forms') or [])}, candidates {len(interactions.get('candidates') or [])}, "
        f"controls: " + ", ".join(f"{key} {value}" for key, value in list(counts.items())[:6])
    )
    links = interactions.get("links") or {}
    out.append(
        f"- links: {links.get('total')} total, {links.get('internal')} internal, "
        f"{len(links.get('external_hosts') or [])} external hosts"
    )
    for item in interactions.get("unobserved") or []:
        out.append(f"- unobserved: {item}")

    architecture = spec.get("information_architecture") or {}
    out.append("")
    out.append("## Information architecture")
    out.append("")
    for key, label in (("primary_nav", "primary"), ("footer_nav", "footer")):
        items = architecture.get(key) or []
        out.append(f"- {label} navigation: {len(items)} destination(s)")
        for item in items[:12]:
            target = item.get("target", "")
            mark = f"-> `{item['target_page_id']}`" if item.get("resolved") else "-> not inspected"
            out.append(f"  - {item.get('label') or '(unlabelled)'}: `{target}` {mark}")
    parents = architecture.get("page_parents") or {}
    if parents:
        out.append(
            "- page parents: "
            + ", ".join(
                f"`{child}` <- `{parent}`" if parent else f"`{child}` (top level)"
                for child, parent in sorted(parents.items())[:12]
            )
        )

    analysis_block = spec.get("analysis") or {}
    out.append("")
    out.append("## Cross-page analysis")
    out.append("")
    out.append("- thresholds: " + json.dumps(analysis_block.get("thresholds") or {}, sort_keys=True))
    regions = analysis_block.get("shared_regions") or []
    shared = [region for region in regions if len(region.get("page_ids") or []) > 1]
    page_local = [region for region in regions if len(region.get("page_ids") or []) < 2]
    out.append(f"- navigation regions shared across pages: {len(shared)}")
    for region in shared:
        out.append(
            f"  - {region.get('kind')} on {len(region.get('page_ids') or [])} page(s) "
            f"({region.get('link_count')} links, {region.get('grouping')}, similarity {region.get('similarity')})"
        )
    # A one-page menu is not shared evidence; counting it keeps it visible without
    # letting it read as a site-wide pattern.
    out.append(f"- navigation regions on a single page: {len(page_local)}")
    groups = analysis_block.get("duplicate_groups") or []
    out.append(f"- near-duplicate page groups: {len(groups)}")
    for group in groups:
        out.append(
            f"  - `{group.get('signature')}` {', '.join(f'`{page_id}`' for page_id in group.get('page_ids') or [])}"
        )
    conflicts = analysis_block.get("conflicts") or []
    out.append(f"- conflicting observations: {len(conflicts)}")
    for conflict in conflicts[:5]:
        out.append(f"  - {conflict.get('scope')} resolved by: {conflict.get('resolution')}")

    if gaps:
        out.append("")
        out.append("## Gaps (first 25)")
        out.append("")
        for gap in gaps[:25]:
            out.append(f"- [{gap.get('reason')}] `{gap.get('scope')}` — {gap.get('impact')}")

    if validation is not None:
        out.append("")
        out.append("## Validation")
        out.append("")
        out.append(f"- result: {'valid' if validation.ok else 'invalid'}")
        if validation.issues:
            out.append("")
            out.append(
                _table(
                    ["severity", "code", "path", "message"],
                    [
                        [issue.severity, issue.code, f"`{issue.path}`", issue.message]
                        for issue in validation.sorted_issues()[:40]
                    ],
                )
            )
        else:
            out.append("- no issues")

    out.append("")
    out.append("## Artifacts")
    out.append("")
    for artifact in source.get("inspection_artifacts") or []:
        out.append(f"- inspection: `{artifact}`")
    out.append("- specification: `website_spec.json`")
    out.append("- validation: `validation.json`")
    out.append("- summary: `website_spec.md`")
    out.append("")
    return "\n".join(out)


def write_artifacts(spec, validation, out_dir, inspection_path=""):
    """Write the three artifacts; return their paths."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    spec_path = out / "website_spec.json"
    summary_path = out / "website_spec.md"
    validation_path = out / "validation.json"
    spec_path.write_text(to_json(spec) + "\n", encoding="utf-8")
    validation_path.write_text(
        json.dumps(validation.to_dict(spec), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    summary_path.write_text(to_markdown(spec, validation, inspection_path) + "\n", encoding="utf-8")
    return spec_path, summary_path, validation_path
