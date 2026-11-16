"""WebsitePlan: a validated, page-aware planning input derived from a WebsiteSpec.

Phase 4 of website reconstruction. Input is a Phase 3 ``WebsiteSpec``; output is a
``WebsitePlan`` plus the plan dict the existing ``PlannerAgent`` already consumes.
Nothing here generates application code, and nothing here changes the
natural-language planning path: ``core.project_contract.validate_plan`` is not
imported by this package.

    import json

    from website_plan import adapt, to_generation_plan, validate_plan

    spec = json.load(open("f22_audit/python.org/spec/website_spec.json"))
    plan = adapt(spec)
    report = validate_plan(plan, spec)
    print(report.ok, plan["project"]["project_type"])
    inputs = to_generation_plan(plan)   # the dict PlannerAgent consumes
"""

from website_plan.adapter import PLAN_VERSION, PlanBuildError, adapt, project_name
from website_plan.planner import (
    INVARIANTS,
    assert_pipeline_ready,
    describe,
    pipeline_readiness,
    to_generation_plan,
)
from website_plan.report import to_json, to_markdown, write_artifacts
from website_plan.validator import PlanIssue, PlanReport, validate_plan

__all__ = [
    "INVARIANTS",
    "PLAN_VERSION",
    "PlanBuildError",
    "PlanIssue",
    "PlanReport",
    "adapt",
    "assert_pipeline_ready",
    "describe",
    "pipeline_readiness",
    "project_name",
    "to_generation_plan",
    "to_json",
    "to_markdown",
    "validate_plan",
    "write_artifacts",
]
