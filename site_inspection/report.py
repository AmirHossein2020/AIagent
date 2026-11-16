"""Reporting for an inspection: what was seen, what was refused, what was missing.

The report never summarises a page as "ok" on the strength of an HTTP status. It
lists what each page actually yielded -- sections, headings, forms, tables,
images, links -- and how many of its claims carry evidence.
"""

import json
from collections import Counter
from pathlib import Path


def to_json(result):
    return json.dumps(result.to_dict(), indent=2, ensure_ascii=False)


def _table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def page_completeness(page):
    return {
        "sections": len(page.structure.get("sections", []) or []),
        "headings": page.structure.get("heading_outline", {}).get("count", 0)
        if isinstance(page.structure.get("heading_outline"), dict)
        else 0,
        "forms": len(page.forms),
        "form_controls": sum(len(form.get("controls", [])) for form in page.forms),
        "tables": len(page.tables),
        "lists": len(page.lists),
        "images": len(page.assets.get("images", []) or []),
        "stylesheets": len(page.assets.get("stylesheets", []) or []),
        "links": page.links.get("total", 0),
        "palette_entries": len(page.styles.get("palette", []) or []),
        "font_stacks": len(page.styles.get("typography", []) or []),
        "interaction_candidates": len(page.interactions.get("candidates", []) or []),
    }


def to_markdown(result):
    summary = result.summary()
    coverage = summary["evidence"]
    out = []
    out.append(f"# Inspection: {result.entry_url or result.requested_url}")
    out.append("")
    out.append(f"- requested: `{result.requested_url}`")
    out.append(f"- entry: `{result.entry_url or '(none)'}`")
    out.append(f"- origin: `{result.origin or '(none)'}`")
    out.append(f"- started: {result.started_at}  ·  finished: {result.finished_at}")
    out.append(f"- duration: {summary['duration_seconds']} s")
    out.append(
        f"- pages: {summary['pages_inspected']} inspected, {summary['pages_failed']} failed, "
        f"{summary['pages_skipped']} skipped  ·  blocked requests: {summary['blocked_requests']}"
    )
    out.append(
        f"- evidence: {coverage['observed']} observed facts, {coverage['inferred']} inferred, "
        f"{coverage['unknown']} unknown  ·  evidence-per-observed-claim: {coverage['evidence_ratio']}"
    )
    if result.limits_hit:
        out.append(f"- limits hit: {', '.join(result.limits_hit)}")
    if result.errors:
        out.append("")
        out.append("## Errors")
        for error in result.errors:
            out.append(f"- **{error.get('stage', '?')}/{error.get('reason', '?')}**: {error.get('detail', '')} `{error.get('url', '')}`")
    if result.notes:
        out.append("")
        out.append("## Notes")
        for note in result.notes:
            out.append(f"- {note}")

    out.append("")
    out.append("## Robots and limits")
    robots = result.robots or {}
    out.append(
        f"- robots.txt: status {robots.get('status', 0)}, allow_all={robots.get('allow_all')}, "
        f"disallow_all={robots.get('disallow_all')}, crawl_delay={robots.get('crawl_delay', 0)}"
    )
    if robots.get("error"):
        out.append(f"- robots.txt note: {robots['error']}")
    out.append(
        f"- limits: pages<={result.limits.get('max_pages')}, depth<={result.limits.get('max_depth')}, "
        f"deadline={result.limits.get('deadline_seconds')} s, "
        f"delay={result.limits.get('politeness_delay_seconds')} s"
    )

    out.append("")
    out.append("## Pages")
    rows = []
    for page in result.pages:
        completeness = page_completeness(page)
        rows.append(
            [
                page.status,
                page.depth,
                f"`{page.url}`"[:90],
                completeness["sections"],
                completeness["headings"],
                completeness["forms"],
                completeness["tables"],
                completeness["images"],
                completeness["links"],
                f"{page.elapsed_seconds}s",
                page.error[:40] if page.error else "ok",
            ]
        )
    out.append(
        _table(
            [
                "status",
                "depth",
                "url",
                "sections",
                "headings",
                "forms",
                "tables",
                "images",
                "links",
                "time",
                "result",
            ],
            rows,
        )
        if rows
        else "_no pages were inspected_"
    )

    for page in result.pages:
        if not page.ok:
            continue
        out.append("")
        out.append(f"### {page.url}")
        identity = page.identity
        title = identity.get("title", {}).get("value", "")
        description = identity.get("meta_description", {}).get("value", "")
        out.append(f"- title: {title!r}  ·  lang: {identity.get('lang', {}).get('value', '')!r}")
        if description:
            out.append(f"- description: {description!r}")
        landmarks = page.structure.get("landmarks", {}).get("value", {})
        out.append(f"- landmarks: {json.dumps(landmarks)}")
        outline = page.structure.get("heading_outline", {})
        if outline:
            sampled = "" if outline.get("sampled", True) else " (sampled to 40)"
            out.append(
                f"- headings: {outline.get('count', 0)}{sampled} "
                f"(h1: {outline.get('h1_count', 0)}) levels={outline.get('levels', [])}"
            )
        rendering = page.structure.get("rendering", {})
        if rendering:
            out.append(f"- rendering: {rendering.get('value')} (inferred, {rendering.get('confidence')})")
        for section in page.structure.get("sections", [])[:8]:
            role = section.get("role", {}).get("value", "")
            out.append(
                f"  - section {section.get('index')} `{section.get('tag')}` role={role} "
                f"heading={section.get('heading', '')!r} text={section.get('text_length')} links={section.get('link_count')}"
            )
        for form in page.forms:
            controls = ", ".join(
                f"{control.get('tag')}[{control.get('type') or '-'}]"
                f"{'*' if control.get('required') else ''}"
                f"={control.get('label') or control.get('name') or '(unlabelled)'}"
                for control in form.get("controls", [])[:8]
            )
            out.append(
                f"- form `{form.get('method')} {form.get('action') or '(no action)'}` "
                f"({form.get('control_count')} controls): {controls}"
            )
        if page.tables:
            for table in page.tables[:3]:
                out.append(
                    f"- table `{table.get('css')}` rows={table.get('row_count')} "
                    f"columns={table.get('columns')} sample={table.get('sample_row')}"
                )
        images = page.assets.get("images", []) or []
        if images:
            without_alt = page.assets.get("images_without_alt", 0)
            out.append(
                f"- images: {page.assets.get('image_count')} on the page, {len(images)} sampled, "
                f"{without_alt} without an alt attribute"
            )
            for image in images[:3]:
                out.append(
                    f"  - `{image.get('src', '')[:80]}` alt={image.get('alt', '')!r} "
                    f"natural={image.get('natural')}"
                )
        if page.styles.get("palette"):
            out.append(
                "- palette: "
                + ", ".join(f"{item['value']}×{item['uses']}" for item in page.styles["palette"][:6])
            )
        if page.styles.get("typography"):
            out.append(
                "- fonts: "
                + ", ".join(f"{item['value']}×{item['uses']}" for item in page.styles["typography"][:3])
            )
        for viewport in page.responsive:
            if "error" in viewport:
                out.append(f"- viewport {viewport.get('viewport')}: measurement failed ({viewport['error']})")
            else:
                out.append(
                    f"- viewport {viewport.get('viewport')}: overflow={viewport.get('overflow')} "
                    f"(scroll {viewport.get('scroll_width')} / client {viewport.get('client_width')})"
                    + (
                        f", hidden links {viewport.get('hidden_links')}"
                        if "hidden_links" in viewport
                        else ""
                    )
                )
        if page.screenshot:
            out.append(f"- screenshot: `{page.screenshot}`")
        if page.unavailable:
            for gap in page.unavailable:
                out.append(f"- unavailable: {gap.get('field')} ({gap.get('reason')}) — {gap.get('detail')}")
        if page.console_errors:
            out.append(f"- console: {len(page.console_errors)} message(s), first: {page.console_errors[0][:120]}")
        if page.failed_requests:
            out.append(f"- failed requests: {len(page.failed_requests)}, first: {page.failed_requests[0][:120]}")

    if result.skipped:
        out.append("")
        out.append("## Skipped")
        reasons = Counter(skip.reason for skip in result.skipped)
        out.append("- by reason: " + ", ".join(f"{reason}×{count}" for reason, count in reasons.most_common()))
        for skip in result.skipped[:40]:
            out.append(f"- [{skip.reason}] `{skip.url}` — {skip.detail}".rstrip(" —"))

    if result.blocked_requests:
        out.append("")
        out.append("## Blocked requests")
        reasons = Counter(item.reason for item in result.blocked_requests)
        out.append("- by reason: " + ", ".join(f"{reason}×{count}" for reason, count in reasons.most_common()))
        for item in result.blocked_requests[:30]:
            out.append(
                f"- [{item.reason}] {item.phase}/{item.resource_type or '?'} `{item.url}` — {item.detail}".rstrip(" —")
            )

    if result.rebinds:
        out.append("")
        out.append("## Rebinding attempts")
        for rebind in result.rebinds:
            out.append(f"- {rebind['host']}: first {rebind['first']} then {rebind['now']}")

    problems = result.evidence_problems()
    out.append("")
    out.append("## Evidence integrity")
    if problems:
        for problem in problems:
            out.append(f"- **PROBLEM**: {problem}")
    else:
        out.append("- every observed fact carries evidence; no inferred fact is missing a confidence")
    out.append("")
    return "\n".join(out)


def write_artifacts(result, out_dir):
    """Write ``inspection.json`` and ``inspection.md``; return their paths."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "inspection.json"
    markdown_path = out / "inspection.md"
    json_path.write_text(to_json(result), encoding="utf-8")
    markdown_path.write_text(to_markdown(result), encoding="utf-8")
    return json_path, markdown_path
