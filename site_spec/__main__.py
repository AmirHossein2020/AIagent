"""``python -m site_spec`` -- build a WebsiteSpec from an inspection.

Two inputs are accepted, because both are useful and neither belongs to a later
phase:

    python -m site_spec f22_audit/python.org/inspection.json --out f22_audit/python.org/spec
    python -m site_spec https://www.python.org/ --max-pages 4 --out f22_audit/python.org

The second form runs the Phase 2 inspection first and keeps its artifacts next to
the specification, so the specification always has a reachable provenance trail.
"""

import argparse
import json
import sys
from pathlib import Path

from site_inspection.limits import InspectionLimits
from site_inspection.report import write_artifacts as write_inspection_artifacts
from site_inspection.runner import inspect_site

from site_spec.builder import SpecBuildError, build_spec
from site_spec.report import write_artifacts
from site_spec.validator import validate_spec


def build_parser():
    parser = argparse.ArgumentParser(
        prog="python -m site_spec",
        description="Build and validate a WebsiteSpec from a site inspection.",
    )
    parser.add_argument("source", help="path to an inspection.json, or a public http(s) URL to inspect")
    parser.add_argument("--out", default="", help="artifact directory (default: alongside the inspection)")
    parser.add_argument("--max-pages", type=int, default=12, help="page budget when inspecting a URL")
    parser.add_argument("--max-depth", type=int, default=2, help="crawl depth when inspecting a URL")
    parser.add_argument("--timeout", type=float, default=180.0, help="inspection wall clock budget")
    parser.add_argument("--json", action="store_true", help="print the specification JSON")
    return parser


def main(argv=None):
    # Site text is arbitrary; a cp1252 console must not become a crash.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):  # pragma: no cover
            pass

    args = build_parser().parse_args(argv)
    source = args.source.strip()
    is_url = source.startswith(("http://", "https://"))
    artifacts = []

    if is_url:
        out_dir = Path(args.out) if args.out else Path("site_spec_artifacts") / _slug(source)
        inspection_dir = out_dir / "inspection"
        print(f"inspecting {source} ...", file=sys.stderr)
        result = inspect_site(
            source,
            limits=InspectionLimits(
                max_pages=args.max_pages,
                max_depth=args.max_depth,
                deadline_seconds=args.timeout,
            ),
            artifacts_dir=inspection_dir,
            log=lambda message: None,
        )
        json_path, _markdown_path = write_inspection_artifacts(result, inspection_dir)
        artifacts.append(str(json_path))
        inspection = json.loads(Path(json_path).read_text(encoding="utf-8"))
        inspection_path = str(json_path)
    else:
        inspection_path = source
        path = Path(source)
        if not path.exists():
            print(f"error: inspection file not found: {source}", file=sys.stderr)
            return 2
        try:
            inspection = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            print(f"error: {source} is not valid JSON: {error}", file=sys.stderr)
            return 2
        artifacts.append(str(path))
        out_dir = Path(args.out) if args.out else path.parent / "spec"

    try:
        spec = build_spec(inspection, artifacts=artifacts)
    except SpecBuildError as error:
        print(f"error: cannot build a specification: {error}", file=sys.stderr)
        return 1

    validation = validate_spec(spec)
    spec_path, summary_path, validation_path = write_artifacts(
        spec, validation, out_dir, inspection_path=inspection_path
    )

    if args.json:
        print(json.dumps(spec, indent=2, ensure_ascii=False))
    else:
        coverage = (spec.get("analysis") or {}).get("coverage") or {}
        provenance = spec.get("provenance_summary") or {}
        print(
            f"pages {len(spec['pages'])} · components {len(spec['components'])} · "
            f"gaps {len(spec['gaps'])} · facts {provenance.get('observed_fields')} observed / "
            f"{provenance.get('inferred_fields')} inferred"
        )
        if coverage.get("pages_failed") or coverage.get("blocked_requests"):
            print(
                f"coverage: failed {coverage.get('pages_failed')} · "
                f"skipped {coverage.get('pages_skipped')} · blocked {coverage.get('blocked_requests')}"
            )
        print(
            f"validation: {'valid' if validation.ok else 'INVALID'} "
            f"({len(validation.errors)} error(s), {len(validation.warnings)} warning(s))"
        )
        for issue in validation.sorted_issues()[:12]:
            print(f"  [{issue.severity}] {issue.code} at {issue.path}: {issue.message}")

    print(f"\nartifacts: {spec_path}  {summary_path}  {validation_path}")
    return 0 if validation.ok else 1


def _slug(text, limit=40):
    cleaned = "".join(character if character.isalnum() or character in ".-" else "-" for character in text)
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return (cleaned.strip("-") or "site")[:limit]


if __name__ == "__main__":
    sys.exit(main())
