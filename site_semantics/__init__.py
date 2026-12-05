"""Semantic analysis: what a reference website does, and what we may build.

Phase B1 of website reconstruction. Input is a validated ``WebsitePlan`` (and,
optionally, the ``InspectionResult`` it came from); output is one
``SemanticAnalysis`` plus one ``ArchitectureDecision``.

Nothing here generates code, imports a model client, opens a network connection
or touches the existing URL pipeline. It is a pure, file-free analysis layer:

    import json

    from site_semantics import analyze, decide, validate_semantics, validate_decision

    plan = json.load(open("f23_audit/dukadoll.com/website_plan.json", encoding="utf-8"))
    analysis = analyze(plan)
    report = validate_semantics(analysis, plan)
    decision = decide(analysis)
    print(report.ok, decision["architecture"], decision["decision_state"])

The four public classifications are ``OBSERVED``, ``STRONGLY_INFERRED``,
``ESSENTIAL_PRODUCT_REQUIREMENT`` and ``UNKNOWN_UNSUPPORTED``.
"""

from site_semantics import assumptions
from site_semantics.analyze import ANALYZER, SEMANTICS_VERSION, AnalysisError, analyze, summary
from site_semantics.architecture import (
    DECISION_VERSION,
    EXECUTABLE_ROUTES,
    decide,
    expected_resources,
    generation_gate,
)
from site_semantics.classify import (
    CLASSIFICATIONS,
    ESSENTIAL_PRODUCT_REQUIREMENT,
    OBSERVED,
    STRONGLY_INFERRED,
    UNKNOWN_UNSUPPORTED,
)
from site_semantics.report import (
    decision_to_json,
    decision_to_markdown,
    to_json,
    to_markdown,
    write_artifacts,
)
from site_semantics.validator import SemanticsReport, validate_decision, validate_semantics

__all__ = [
    "ANALYZER",
    "AnalysisError",
    "CLASSIFICATIONS",
    "DECISION_VERSION",
    "ESSENTIAL_PRODUCT_REQUIREMENT",
    "EXECUTABLE_ROUTES",
    "OBSERVED",
    "SEMANTICS_VERSION",
    "STRONGLY_INFERRED",
    "SemanticsReport",
    "UNKNOWN_UNSUPPORTED",
    "analyze",
    "assumptions",
    "decide",
    "decision_to_json",
    "expected_resources",
    "generation_gate",
    "decision_to_markdown",
    "summary",
    "to_json",
    "to_markdown",
    "validate_decision",
    "validate_semantics",
    "write_artifacts",
]
