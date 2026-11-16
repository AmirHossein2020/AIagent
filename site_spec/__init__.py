"""WebsiteSpec: a validated, evidence-backed description of an inspected website.

Phase 3 of website reconstruction. Input is a Phase 2 inspection result; output is
one specification plus a validation report. Nothing here generates an application,
and nothing here is consumed by the Planner yet -- ``site_spec`` imports
``site_inspection`` and the Python standard library only.

    from site_spec import build_spec, validate_spec
    import json

    inspection = json.load(open("f22_audit/python.org/inspection.json", encoding="utf-8"))
    spec = build_spec(inspection)
    report = validate_spec(spec)
    print(report.ok, report.summary())
"""

from site_spec.builder import SPEC_VERSION, SpecBuildError, build_spec
from site_spec.report import to_json, to_markdown, write_artifacts
from site_spec.validator import Issue, ValidationReport, validate_spec

__all__ = [
    "SPEC_VERSION",
    "Issue",
    "SpecBuildError",
    "ValidationReport",
    "build_spec",
    "to_json",
    "to_markdown",
    "validate_spec",
    "write_artifacts",
]
