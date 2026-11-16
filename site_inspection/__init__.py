"""Site inspection: turn a public URL into bounded, evidence-backed observations.

This package is deliberately isolated from the generation pipeline. Nothing in
``agents/``, ``core/`` or the orchestrator imports it, and it imports only the
browser launcher from ``f19_browser`` (the one piece of browser lifecycle that
already exists and is proven).

Phase 2 scope: inspect, do not generate.

    from site_inspection import inspect_site, InspectionLimits

    result = inspect_site("https://www.python.org/", InspectionLimits(max_pages=3))
    print(result.summary)
"""

from site_inspection.limits import InspectionLimits
from site_inspection.model import (
    BASIS_INFERRED,
    BASIS_OBSERVED,
    BASIS_UNKNOWN,
    BlockedRecord,
    InspectionResult,
    PageRecord,
    SkipRecord,
    evidence,
    fact,
)
from site_inspection.runner import inspect_site
from site_inspection.urls import AddressPolicy, UrlGuard, UrlRejected, canonicalize

__all__ = [
    "AddressPolicy",
    "BASIS_INFERRED",
    "BASIS_OBSERVED",
    "BASIS_UNKNOWN",
    "BlockedRecord",
    "InspectionLimits",
    "InspectionResult",
    "PageRecord",
    "SkipRecord",
    "UrlGuard",
    "UrlRejected",
    "canonicalize",
    "evidence",
    "fact",
    "inspect_site",
]
