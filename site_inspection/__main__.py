"""``python -m site_inspection <url>`` -- inspect one public site, print a summary.

Phase 2 stops at inspection: nothing here generates an application.
"""

import argparse
import json
import sys

from site_inspection.limits import InspectionLimits
from site_inspection.report import page_completeness, write_artifacts
from site_inspection.runner import inspect_site
from site_inspection.urls import AddressPolicy


def build_parser():
    parser = argparse.ArgumentParser(
        prog="python -m site_inspection",
        description="Inspect a public website and record bounded, evidence-backed observations.",
    )
    parser.add_argument("url", help="public http(s) URL to inspect")
    parser.add_argument("--max-pages", type=int, default=12, help="page budget (default 12)")
    parser.add_argument("--max-depth", type=int, default=2, help="crawl depth (default 2)")
    parser.add_argument("--timeout", type=float, default=180.0, help="wall clock budget in seconds")
    parser.add_argument("--out", default="", help="artifact directory (default site_inspection_artifacts/<host>)")
    parser.add_argument("--include-subdomains", action="store_true", help="allow same-site subdomains as crawl targets")
    parser.add_argument("--allow-port", type=int, action="append", default=[], help="extra port to allow (repeatable)")
    parser.add_argument("--no-mobile", action="store_true", help="skip the phone-width layout measurement")
    parser.add_argument("--no-screenshots", action="store_true", help="do not capture screenshots")
    parser.add_argument("--json", action="store_true", help="print the full result JSON instead of a summary")
    parser.add_argument(
        "--allow-local-fixture",
        action="store_true",
        help="allow loopback/private addresses (local fixtures and tests only; never for a real site)",
    )
    return parser


def main(argv=None):
    # Page titles, labels and notes are arbitrary text from a remote site. A
    # cp1252 console must not turn that into a crash.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):  # pragma: no cover - exotic streams
            pass
    args = build_parser().parse_args(argv)
    limits = InspectionLimits(
        max_pages=args.max_pages,
        max_depth=args.max_depth,
        deadline_seconds=args.timeout,
        include_subdomains=args.include_subdomains,
        measure_mobile=not args.no_mobile,
        capture_screenshots=not args.no_screenshots,
        address_policy=AddressPolicy(
            allow_loopback=args.allow_local_fixture,
            allow_private=args.allow_local_fixture,
            allowed_ports=tuple(args.allow_port),
        ),
    )

    result = inspect_site(
        args.url,
        limits=limits,
        artifacts_dir=args.out or None,
        log=lambda message: print(message, file=sys.stderr),
    )

    out_dir = args.out or f"site_inspection_artifacts/{result.origin.split('//')[-1] or 'site'}"
    json_path, markdown_path = write_artifacts(result, out_dir)

    if args.json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        summary = result.summary()
        print(f"\ninspected {summary['pages_inspected']} page(s) of {result.entry_url or args.url}")
        print(
            f"failed {summary['pages_failed']} · skipped {summary['pages_skipped']} · "
            f"blocked requests {summary['blocked_requests']} · {summary['duration_seconds']}s"
        )
        for page in result.pages:
            if not page.ok:
                print(f"  [{page.status}] {page.url}  FAILED {page.error[:80]}")
                continue
            completeness = page_completeness(page)
            print(
                f"  [{page.status}] {page.url}  sections={completeness['sections']} "
                f"headings={completeness['headings']} forms={completeness['forms']} "
                f"tables={completeness['tables']} images={completeness['images']} "
                f"links={completeness['links']}"
            )
        if result.errors:
            print("\nerrors:")
            for error in result.errors:
                print(f"  {error.get('stage')}/{error.get('reason')}: {error.get('detail')}")

    print(f"\nartifacts: {json_path}  {markdown_path}")
    return 0 if result.pages else 1


if __name__ == "__main__":
    sys.exit(main())
