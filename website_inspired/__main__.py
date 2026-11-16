"""End-to-end CLI: reference URL (or plan) -> brief -> new site -> build -> browser.

    python -m website_inspired https://books.toscrape.com/ --out f23_audit/books --build
    python -m website_inspired f23_audit/python.org/plan/website_plan.json --brief-only
    python -m website_inspired f23_audit/books/website_brief.json --generate --verify

The first stage is the unchanged Phase 1-4 pipeline (inspection, specification, plan).
The second is Phase 6: understanding becomes a brief, and the brief becomes a site.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from website_inspired.brief import BRIEF_VERSION, build_brief, validate_brief
from website_inspired.generate import (
    GenerationError,
    check_project,
    generate_project,
    load_plan,
    write_artifacts,
)


def _slug(text, limit=40):
    cleaned = "".join(character if character.isalnum() or character in ".-" else "-" for character in text)
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-")[:limit] or "site"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="python -m website_inspired",
        description="Generate an independent website inspired by a reference website.",
    )
    parser.add_argument("source", help="http(s) URL, website_plan.json, website_spec.json, inspection.json or website_brief.json")
    parser.add_argument("--out", default="", help="artifact directory for website_brief.json/.md")
    parser.add_argument("--output-root", default="output", help="parent directory for the generated project")
    parser.add_argument("--project-name", default="", help="override the generated project directory name")
    parser.add_argument("--max-pages", type=int, default=8, help="page budget when inspecting a URL")
    parser.add_argument("--max-depth", type=int, default=1, help="crawl depth when inspecting a URL")
    parser.add_argument("--timeout", type=float, default=120.0, help="inspection wall clock budget")
    parser.add_argument("--brief-only", action="store_true", help="write the brief and stop")
    parser.add_argument("--generate", action="store_true", help="write the application (default when not --brief-only)")
    parser.add_argument("--build", action="store_true", help="npm install and npm run build the generated site")
    parser.add_argument("--verify", action="store_true", help="drive the built site in Chromium (implies --build)")
    parser.add_argument("--screenshots", default="", help="directory for desktop and mobile screenshots")
    parser.add_argument("--json", action="store_true", help="print the brief JSON")
    return parser


def _brief_from_source(source, args):
    path = Path(str(source))
    if path.suffix == ".json" and path.exists():
        document = json.loads(path.read_text(encoding="utf-8"))
        if document.get("brief_version") == BRIEF_VERSION:
            return document, document, str(path)
    plan = load_plan(
        source,
        artifacts_dir=args.out or None,
        max_pages=args.max_pages,
        max_depth=args.max_depth,
        timeout=args.timeout,
        log=lambda message: print(message, file=sys.stderr),
    )
    return build_brief(plan), plan, ""


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):  # pragma: no cover
            pass

    args = build_parser().parse_args(argv)
    source = args.source.strip()
    is_url = source.startswith(("http://", "https://"))
    out_dir = Path(args.out) if args.out else (
        Path("f23_audit") / _slug(source.split("//")[1]) if is_url else Path(source).parent
    )

    try:
        brief, plan, brief_path = _brief_from_source(source, args)
    except (GenerationError, ValueError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    problems = validate_brief(brief, plan)
    if problems:
        print("error: the brief is not usable:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    json_path, markdown_path = write_artifacts(brief, out_dir, plan_path=brief_path)
    category = brief["category"]
    brand = brief["brand"]
    site = brief["site"]
    if args.json:
        print(json.dumps(brief, indent=2, ensure_ascii=False))
    else:
        print(
            f"reference: {brief['reference']['url']} -> {category['label']} "
            f"({category['basis']}, confidence {category['confidence']})"
        )
        print(f"new site: {brand['name']} — {brand['tagline']}")
        print(f"pages: {len(site['pages'])} · " + "  ".join(f"{page['route']} ({page['nav_label']})" for page in site["pages"]))
        implemented = [workflow["name"] for workflow in brief["reference"]["workflows"] if workflow["status"] == "implemented"]
        print(f"workflows implemented: {', '.join(implemented) or 'none'}")
        print(f"brief: {json_path}  {markdown_path}")

    if args.brief_only:
        return 0

    try:
        project = generate_project(
            plan=plan or None,
            brief=brief,
            project_name=args.project_name or None,
            output_root=args.output_root,
        )
    except GenerationError as error:
        print(f"error: cannot generate the site: {error}", file=sys.stderr)
        return 1
    print(f"\ngenerated: {project.root} ({len(project.files)} files)")
    for route, page_id in project.routes.items():
        print(f"  #{route} -> {page_id}")

    if args.build or args.verify:
        from website_plan.generate import build_frontend, install_dependencies

        installed = install_dependencies(project, log=lambda message: print(f"  {message}"))
        print(f"install: {'passed' if installed.ok else 'FAILED'} — {installed.output.strip()[:300]}")
        if not installed.ok:
            return 1
        built = build_frontend(project)
        tail = built.output.strip().splitlines()[-1] if built.output.strip() else ""
        print(f"build: {'passed' if built.ok else 'FAILED'} in {built.seconds:.1f}s — {tail}")
        if not built.ok:
            return 1

    if args.verify:
        from website_inspired.verify import verify_project

        report = verify_project(
            project,
            plan=plan,
            screenshots_dir=args.screenshots or None,
            log=lambda message: print(f"  {message}", file=sys.stderr),
        )
        report_path = out_dir / "verification.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        markdown_path = out_dir / "verification.md"
        markdown_path.write_text(report.to_markdown(), encoding="utf-8")
        print(f"\nverification: {'PASSED' if report.ok else 'FAILED'} ({report.summary()})")
        for check in report.failures:
            print(f"  FAILED {check.name}: {check.detail}")
        print(f"  report: {report_path}  {markdown_path}")
        return 0 if report.ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
