"""WebsitePlan CLI: specification (or URL) -> structured planning input.

    python -m website_plan f22_audit/python.org/spec/website_spec.json
    python -m website_plan https://www.python.org/ --out website_plan_artifacts/python

The URL form reuses the Phase 2 inspector and the Phase 3 builder; it does not
re-implement either. Only validated specifications are adapted, and an invalid plan
never leaves this command with exit code 0.
"""

import argparse
import json
import sys
from pathlib import Path

from site_inspection.limits import InspectionLimits
from site_inspection.runner import inspect_site
from site_inspection.report import write_artifacts as write_inspection_artifacts
from site_spec import SpecBuildError, build_spec, validate_spec
from website_plan.adapter import PlanBuildError, adapt
from website_plan.planner import pipeline_readiness, to_generation_plan
from website_plan.report import write_artifacts
from website_plan.validator import validate_plan


def build_parser():
    parser = argparse.ArgumentParser(
        prog="python -m website_plan",
        description="Turn a WebsiteSpec (or a website URL) into a validated WebsitePlan.",
    )
    parser.add_argument("source", help="path to a website_spec.json or inspection.json, or an http(s) URL")
    parser.add_argument("--out", default="", help="artifact directory (default: alongside the specification)")
    parser.add_argument("--max-pages", type=int, default=8, help="page budget when inspecting a URL")
    parser.add_argument("--max-depth", type=int, default=1, help="crawl depth when inspecting a URL")
    parser.add_argument("--timeout", type=float, default=120.0, help="inspection wall clock budget")
    parser.add_argument("--json", action="store_true", help="print the website plan JSON")
    parser.add_argument(
        "--generation-plan",
        action="store_true",
        help="also write planner_input.json (the dict PlannerAgent consumes)",
    )
    parser.add_argument(
        "--generate",
        action="store_true",
        help="generate the runnable application from the plan into OUTPUT_ROOT/<project name>",
    )
    parser.add_argument("--install", action="store_true", help="npm install the generated frontend (implies --generate)")
    parser.add_argument("--build", action="store_true", help="npm run build the generated frontend (implies --install)")
    parser.add_argument("--output-root", default="output", help="parent directory for a generated project")
    parser.add_argument("--project-name", default="", help="override the generated project and directory name")
    return parser


def _slug(text, limit=40):
    cleaned = "".join(character if character.isalnum() or character in ".-" else "-" for character in text)
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-")[:limit] or "site"


def _load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _spec_from_path(path):
    """Read a specification, or build one from an inspection result."""
    document = _load_json(path)
    if not isinstance(document, dict):
        raise PlanBuildError("invalid_input", f"{path} is not a JSON object")
    if "spec_version" in document:
        return document, str(path), []
    if "inspection_version" in document:
        spec = build_spec(document, artifacts=[str(path)])
        return spec, str(path), [str(path)]
    raise PlanBuildError(
        "unknown_input",
        f"{path} is neither a WebsiteSpec (spec_version) nor an inspection result (inspection_version)",
    )


def _spec_from_url(url, args, out_dir):
    inspection_dir = out_dir / "inspection"
    print(f"inspecting {url} ...", file=sys.stderr)
    result = inspect_site(
        url,
        limits=InspectionLimits(
            max_pages=args.max_pages,
            max_depth=args.max_depth,
            deadline_seconds=args.timeout,
        ),
        artifacts_dir=inspection_dir,
        log=lambda message: None,
    )
    json_path, _markdown = write_inspection_artifacts(result, inspection_dir)
    inspection = _load_json(json_path)
    spec = build_spec(inspection, artifacts=[str(json_path)])
    return spec, str(json_path), [str(json_path)]


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):  # pragma: no cover
            pass

    args = build_parser().parse_args(argv)
    source = args.source.strip()
    is_url = source.startswith(("http://", "https://"))

    if is_url:
        out_dir = Path(args.out) if args.out else Path("website_plan_artifacts") / _slug(source)
        spec, spec_path, _artifacts = _spec_from_url(source, args, out_dir)
    else:
        path = Path(source)
        if not path.exists():
            print(f"error: input not found: {source}", file=sys.stderr)
            return 2
        try:
            spec, spec_path, _artifacts = _spec_from_path(path)
        except (json.JSONDecodeError, PlanBuildError, SpecBuildError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
        out_dir = Path(args.out) if args.out else path.parent / "plan"

    spec_report = validate_spec(spec)
    if not spec_report.ok:
        first = spec_report.errors[0]
        print(
            f"error: the specification does not validate ({first.code} at {first.path}: {first.message})",
            file=sys.stderr,
        )
        return 1

    try:
        plan = adapt(spec)
    except PlanBuildError as error:
        print(f"error: cannot build a plan: {error}", file=sys.stderr)
        return 1

    report = validate_plan(plan, spec)
    plan_paths = write_artifacts(plan, report, out_dir, spec_path=spec_path)
    readiness = pipeline_readiness(plan)

    generation_path = ""
    if args.generation_plan:
        try:
            generation = to_generation_plan(plan)
        except PlanBuildError as error:
            print(f"error: cannot produce a generation plan: {error}", file=sys.stderr)
        else:
            target = Path(out_dir) / "planner_input.json"
            target.write_text(json.dumps(generation, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            generation_path = str(target)

    if args.json:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
    else:
        project = plan.get("project") or {}
        print(
            f"pages {len(plan.get('pages') or [])} · routes {len(plan.get('routes') or [])} · "
            f"resources {len(plan.get('resources') or [])} · type {project.get('project_type')}"
        )
        print(
            f"validation: {'valid' if report.ok else 'INVALID'} "
            f"({len(report.errors)} error(s), {len(report.warnings)} warning(s))"
        )
        for issue in report.sorted_issues()[:12]:
            print(f"  [{issue.severity}] {issue.code} at {issue.path}: {issue.message}")
        print(
            f"current pipeline can consume this plan: {'yes' if readiness['ready'] else 'no'}"
            + ("" if readiness["ready"] else " — " + "; ".join(readiness["reasons"]))
        )

    print("\nartifacts: " + "  ".join(plan_paths) + (f"  {generation_path}" if generation_path else ""))

    # Generation is opt-in: planning a site must stay possible without Node, and a
    # plan that is valid but not renderable must still produce its artifacts.
    if args.generate or args.install or args.build:
        from website_plan.generate import (
            GenerationError,
            build_frontend,
            generate_project,
            install_dependencies,
        )

        try:
            project = generate_project(plan, project_name=args.project_name or None, output_root=args.output_root)
        except GenerationError as error:
            print(f"error: cannot generate the application: {error}", file=sys.stderr)
            return 1
        print(f"\ngenerated: {project.root} ({len(project.files)} files, {len(project.routes)} route(s))")
        for route, page_id in sorted(project.routes.items()):
            print(f"  #{route} -> {page_id}")
        if args.install or args.build:
            installed = install_dependencies(project, log=lambda message: print(f"  {message}"))
            print(f"install: {'passed' if installed.ok else 'FAILED'} — {installed.output.strip()[:300]}")
            if not installed.ok:
                return 1
        if args.build:
            built = build_frontend(project)
            tail = built.output.strip().splitlines()[-1] if built.output.strip() else ""
            print(f"build: {'passed' if built.ok else 'FAILED'} in {built.seconds:.1f}s — {tail}")
            if not built.ok:
                return 1
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
