"""The contract and lifecycle foundation for future Full-Stack generation.

This package is the approved D0 boundary: :mod:`fullstack.contract` owns the
authoritative application specification, :mod:`fullstack.approvals` owns the
records that authorise parts of it, :mod:`fullstack.lifecycle` owns the six gated
stages, :mod:`fullstack.draft` produces the weakest contract the evidence supports
and :mod:`fullstack.results` names the result codes.

It generates nothing. There is no Django app writer, no serializer, no route and no
TypeScript client here: ``site_pipeline.gate`` still refuses ``full_stack`` with
``refused.full_stack_not_enabled`` and this package does not widen that gate.
"""

from fullstack import access, approvals, contract, draft, lifecycle, migrate, operations, results

__all__ = [
    "access",
    "approvals",
    "contract",
    "draft",
    "lifecycle",
    "migrate",
    "operations",
    "results",
]
