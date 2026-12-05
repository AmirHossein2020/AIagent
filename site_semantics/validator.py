"""Validate a SemanticAnalysis and an ArchitectureDecision on their own terms.

Every invariant here exists because its violation would let the artifact claim
more than the inspection saw. The important ones:

* ``inspection_sufficiency.negative_conclusion_allowed`` may only be true when the
  inspection was sufficient -- coverage never silently authorises "it is absent";
* ``OBSERVED`` requires evidence and confidence 1.0, and no finding may cite
  evidence of a kind the inspection does not produce or a page the plan does not
  declare;
* ``STRONGLY_INFERRED`` requires at least two independent signal groups;
* ``ESSENTIAL_PRODUCT_REQUIREMENT`` requires an assumption, and an *approved*
  requirement must point at an assumption in this same analysis that really does
  permit it;
* ``UNKNOWN_UNSUPPORTED`` can never be required, scheduled or built.
"""

from dataclasses import dataclass, field

from core.domain import NAME_RE
from site_inspection.model import EVIDENCE_KINDS
from site_semantics import classify, entities as entity_module, signals as catalogue
from site_semantics.architecture import EXECUTABLE_ROUTES, expected_resources
from site_semantics.assumptions import AssumptionError, _validate_entry

SEMANTICS_VERSIONS = ("1.0",)
DECISION_VERSIONS = ("1.0", "1.1")

# Evidence that points at a specific element rather than a page.
ELEMENT_EVIDENCE = ("selector", "form", "link")
WRITE_OPERATIONS = ("create", "edit", "delete")

REQUIRED_ANALYSIS_KEYS = (
    "semantics_version",
    "source",
    "inspection_sufficiency",
    "entities",
    "capabilities",
    "unknown_ledger",
    "evidence_index",
    "provenance_summary",
)

REQUIRED_DECISION_KEYS = (
    "decision_version",
    "architecture",
    "decision_state",
    "rule_id",
    "rationale",
    "required_capabilities",
    "backend_scope",
    "evidence",
    "reversal_conditions",
    "generation_route",
)

ERROR = "error"
WARNING = "warning"


@dataclass
class Issue:
    severity: str
    code: str
    path: str
    message: str

    def to_dict(self):
        return {
            "severity": self.severity,
            "code": self.code,
            "path": self.path,
            "message": self.message,
        }


@dataclass
class SemanticsReport:
    issues: list = field(default_factory=list)

    @property
    def errors(self):
        return [issue for issue in self.issues if issue.severity == ERROR]

    @property
    def warnings(self):
        return [issue for issue in self.issues if issue.severity == WARNING]

    @property
    def ok(self):
        return not self.errors

    def error(self, code, path, message):
        self.issues.append(Issue(ERROR, code, path, message))

    def warn(self, code, path, message):
        self.issues.append(Issue(WARNING, code, path, message))

    def sorted_issues(self):
        return sorted(self.issues, key=lambda issue: (issue.path, issue.code, issue.message))

    def summary(self):
        codes = {}
        for issue in self.issues:
            codes[issue.code] = codes.get(issue.code, 0) + 1
        return dict(sorted(codes.items()))

    def to_dict(self):
        return {
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [issue.to_dict() for issue in self.sorted_issues()],
        }


def _declared_pages(plan):
    pages = {}
    for page in (plan or {}).get("pages") or []:
        if isinstance(page, dict) and page.get("id"):
            pages[str(page["id"])] = str(page.get("url") or "")
    return pages


def _check_evidence(entries, path, report, declared, index=None, page_ids=None):
    """Validate citations that are either inline objects or evidence-index ids.

    ``page_ids``, when given, is the finding's own page set: a citation that
    resolves to a different page is rejected, so an observed control cannot be
    supported by a page it was never seen on.
    """
    allowed = set(page_ids or ())
    for position, reference in enumerate(entries or []):
        ref_path = f"{path}[{position}]"
        if isinstance(reference, str):
            resolved = (index or {}).get(reference)
            if resolved is None:
                report.error(
                    "evidence.undeclared_reference",
                    ref_path,
                    f"evidence {reference!r} is not declared in the evidence index",
                )
                continue
            reference = resolved
        if not isinstance(reference, dict):
            report.error("evidence.type", ref_path, "evidence must be an object")
            continue
        kind = reference.get("kind")
        if kind not in EVIDENCE_KINDS:
            report.error("evidence.unknown_kind", f"{ref_path}.kind", f"unknown evidence kind {kind!r}")
        if not str(reference.get("ref") or "").strip():
            report.error("evidence.empty_ref", f"{ref_path}.ref", "evidence needs a non-empty ref")
        page_id = str(reference.get("page_id") or "")
        if not page_id:
            report.error("evidence.missing_page_id", f"{ref_path}.page_id", "evidence must name its plan page")
            continue
        if declared:
            if page_id not in declared:
                report.error(
                    "evidence.unknown_page", f"{ref_path}.page_id", f"page {page_id!r} is not declared by the plan"
                )
            elif str(reference.get("page") or "") != declared[page_id]:
                report.error(
                    "evidence.page_mismatch",
                    f"{ref_path}.page",
                    f"page URL does not match the plan's URL for {page_id!r}",
                )
        if allowed and page_id not in allowed:
            report.error(
                "evidence.foreign_page",
                f"{ref_path}.page_id",
                f"evidence was recorded on page {page_id!r}, which is not one of this finding's pages",
            )
        signal = reference.get("signal")
        if signal and signal not in catalogue.SIGNALS:
            report.error("evidence.unknown_signal", f"{ref_path}.signal", f"unknown signal {signal!r}")


def _check_classification(item, path, report, *, groups_required=2):
    classification = item.get("classification")
    if classification not in classify.CLASSIFICATIONS:
        report.error(
            "classification.value",
            f"{path}.classification",
            f"{classification!r} is not one of {classify.CLASSIFICATIONS}",
        )
        return
    basis = item.get("basis")
    expected = classify.BASIS_OF[classification]
    if basis != expected:
        report.error(
            "classification.basis",
            f"{path}.basis",
            f"{classification} must be recorded with basis {expected!r}, not {basis!r}",
        )
    confidence = item.get("confidence")
    if not isinstance(confidence, (int, float)) or not 0.0 <= float(confidence) <= 1.0:
        report.error("classification.confidence", f"{path}.confidence", f"confidence {confidence!r} is outside 0..1")
        confidence = 0.0
    evidence = item.get("evidence") or []
    if classification == classify.OBSERVED:
        if not evidence:
            report.error("finding.observed_without_evidence", path, "an observed finding must cite evidence")
        if round(float(confidence), 2) != classify.CONFIDENCE_OBSERVED:
            report.error(
                "confidence.observed_discounted",
                f"{path}.confidence",
                "an observed finding keeps evidence confidence 1.0; coverage is reported separately",
            )
    if classification == classify.STRONGLY_INFERRED:
        groups = item.get("signal_groups") or []
        # Groups that rest on the same observation (two route-derived signals)
        # count once, exactly as they do in classify.evaluate.
        if len(classify.independent_groups(groups)) < groups_required:
            report.error(
                "finding.single_signal_inference",
                f"{path}.signal_groups",
                f"a strongly inferred finding needs {groups_required} independent signal groups",
            )
        if float(confidence) < 0.6:
            report.error(
                "confidence.inference_too_low", f"{path}.confidence", "a strongly inferred finding needs confidence >= 0.6"
            )
    if classification == classify.ESSENTIAL_PRODUCT_REQUIREMENT:
        if not item.get("requires_assumption"):
            report.error(
                "requirement.missing_assumption",
                path,
                "a product requirement is only implementable through an assumption",
            )
        if item.get("assumption_status") not in ("approved", "unapproved", None):
            report.error(
                "requirement.assumption_status",
                f"{path}.assumption_status",
                f"unknown assumption status {item.get('assumption_status')!r}",
            )
    if classification == classify.UNKNOWN_UNSUPPORTED and float(confidence) != 0.0:
        report.error(
            "confidence.unknown_nonzero",
            f"{path}.confidence",
            "an unsupported finding carries no confidence",
        )


def validate_semantics(analysis, plan=None):
    """Return a report for ``analysis``; never raises for a bad artifact."""
    report = SemanticsReport()
    if not isinstance(analysis, dict):
        report.error("schema.analysis_type", "$", "the analysis must be a JSON object")
        return report

    if analysis.get("semantics_version") not in SEMANTICS_VERSIONS:
        report.error(
            "schema.version",
            "$.semantics_version",
            f"unsupported semantics_version {analysis.get('semantics_version')!r}",
        )
    for key in REQUIRED_ANALYSIS_KEYS:
        if key not in analysis:
            report.error("schema.missing_key", f"$.{key}", f"required key '{key}' is missing")

    if not isinstance(analysis.get("source"), dict):
        report.error("schema.source", "$.source", "source must be an object")

    declared = _declared_pages(plan)

    # --- sufficiency ------------------------------------------------------
    sufficiency = analysis.get("inspection_sufficiency") or {}
    status = sufficiency.get("status")
    if status not in ("sufficient", "partial", "insufficient"):
        report.error("sufficiency.status", "$.inspection_sufficiency.status", f"unknown status {status!r}")
    if sufficiency.get("negative_conclusion_allowed") and status != "sufficient":
        report.error(
            "sufficiency.absence_from_partial_crawl",
            "$.inspection_sufficiency.negative_conclusion_allowed",
            "absence may only be concluded when the inspection was sufficient",
        )
    if not isinstance(sufficiency.get("pages_visited"), int):
        report.error("sufficiency.pages", "$.inspection_sufficiency.pages_visited", "pages_visited must be an integer")

    # --- evidence index ---------------------------------------------------
    evidence_index = analysis.get("evidence_index")
    if not isinstance(evidence_index, dict):
        report.error("schema.evidence_index", "$.evidence_index", "evidence_index must be an object")
        evidence_index = {}
    for identifier, reference in sorted(evidence_index.items()):
        _check_evidence([reference], f"$.evidence_index['{identifier}']", report, declared, evidence_index)

    # --- entities ---------------------------------------------------------
    for position, entity in enumerate(analysis.get("entities") or []):
        path = f"$.entities[{position}]"
        if not isinstance(entity, dict):
            report.error("entity.type", path, "an entity must be an object")
            continue
        name = str(entity.get("name") or "")
        if not NAME_RE.match(name):
            report.error("entity.name", f"{path}.name", f"{name!r} is not a resource-compatible name")
        _check_classification(entity, path, report)
        _check_evidence(entity.get("evidence"), f"{path}.evidence", report, declared, evidence_index)
        for field_path, message in entity_module.field_problems(entity, path):
            report.error("entity.field", field_path, message)
        if entity.get("classification") == classify.STRONGLY_INFERRED and str(entity.get("prefix") or "") == "":
            report.error("entity.no_family", path, "a strongly inferred entity must name the route family it came from")

    # --- relationships ----------------------------------------------------
    for position, relationship in enumerate(analysis.get("relationships") or []):
        path = f"$.relationships[{position}]"
        if not isinstance(relationship, dict):
            report.error("relationship.type", path, "a relationship must be an object")
            continue
        _check_classification(relationship, path, report)
        _check_evidence(relationship.get("evidence"), f"{path}.evidence", report, declared, evidence_index)
        if relationship.get("weak") and relationship.get("classification") != classify.UNKNOWN_UNSUPPORTED:
            report.error(
                "relationship.weak_promoted",
                path,
                "a relationship resting only on route nesting is a weak candidate and cannot be inferred",
            )

    # --- capabilities -----------------------------------------------------
    approved_assumptions = (analysis.get("assumptions") or {}).get("approved") or []
    permits = {}
    for entry in approved_assumptions:
        try:
            assumption = _validate_entry(entry, 0)
        except AssumptionError as error:
            report.error(
                "assumption.invalid", "$.assumptions.approved", f"an approved assumption does not validate: {error}"
            )
            continue
        if not assumption.binds(analysis.get("source") or {}):
            report.error(
                "assumption.foreign_site",
                "$.assumptions.approved",
                f"assumption {assumption.assumption_id!r} is bound to {assumption.site!r}, "
                "which is not this reference",
            )
        for capability in assumption.permitted_capabilities:
            permits[capability] = assumption.assumption_id

    for position, capability in enumerate(analysis.get("capabilities") or []):
        path = f"$.capabilities[{position}]"
        if not isinstance(capability, dict):
            report.error("capability.type", path, "a capability must be an object")
            continue
        capability_id = str(capability.get("id") or "")
        if capability_id not in catalogue.CAPABILITY_KIND:
            report.error(
                "capability.unknown", f"{path}.id", f"{capability_id!r} is not a catalogued capability"
            )
        _check_classification(capability, path, report)
        observed_pages = (
            capability.get("page_ids") if capability.get("classification") == classify.OBSERVED else None
        )
        _check_evidence(
            capability.get("evidence"),
            f"{path}.evidence",
            report,
            declared,
            evidence_index,
            page_ids=observed_pages,
        )
        if capability.get("assumption_status") == "approved":
            assumption_id = str(capability.get("assumption_id") or "")
            if not assumption_id:
                report.error("capability.approved_without_id", path, "an approved capability must name its assumption")
            elif permits.get(capability_id) != assumption_id:
                report.error(
                    "capability.approval_not_scoped",
                    f"{path}.assumption_id",
                    f"assumption {assumption_id!r} does not permit {capability_id!r}",
                )
        if capability.get("assumption_id") and capability_id in permits:
            if permits[capability_id] != capability.get("assumption_id"):
                report.error(
                    "capability.assumption_mismatch",
                    f"{path}.assumption_id",
                    "the capability names an assumption that does not permit it",
                )

    # --- workflows --------------------------------------------------------
    for position, workflow in enumerate(analysis.get("workflows") or []):
        path = f"$.workflows[{position}]"
        if not isinstance(workflow, dict):
            report.error("workflow.type", path, "a workflow must be an object")
            continue
        steps = workflow.get("steps") or []
        if not steps:
            report.error("workflow.no_steps", path, "a workflow needs at least one step")
        orders = [step.get("order") for step in steps if isinstance(step, dict)]
        if orders != sorted(orders):
            report.error("workflow.step_order", f"{path}.steps", "workflow steps must be ordered")
        observed = all(bool(step.get("observed")) for step in steps if isinstance(step, dict))
        if workflow.get("status") == "complete" and not observed:
            report.error(
                "workflow.complete_with_unobserved_step",
                f"{path}.status",
                "a workflow with an unobserved step is partial",
            )
        if workflow.get("classification") == classify.OBSERVED and not observed:
            report.error(
                "workflow.observed_with_gap",
                f"{path}.classification",
                "a workflow cannot be OBSERVED when a step was never inspected",
            )
        _check_evidence(workflow.get("evidence"), f"{path}.evidence", report, declared, evidence_index)

    # --- unknowns ---------------------------------------------------------
    sufficiency_allows = bool(sufficiency.get("negative_conclusion_allowed"))
    for position, entry in enumerate(analysis.get("unknown_ledger") or []):
        path = f"$.unknown_ledger[{position}]"
        if not isinstance(entry, dict):
            report.error("unknown.type", path, "an unknown entry must be an object")
            continue
        if entry.get("classification") != classify.UNKNOWN_UNSUPPORTED:
            report.error(
                "unknown.promoted",
                f"{path}.classification",
                "an unknown finding must stay UNKNOWN_UNSUPPORTED",
            )
        if entry.get("conclusive") and not sufficiency_allows:
            report.error(
                "unknown.conclusive_from_partial_crawl",
                f"{path}.conclusive",
                "absence cannot be conclusive when the inspection did not cover the site",
            )
        if not str(entry.get("explanation") or "").strip():
            report.error("unknown.explanation", f"{path}.explanation", "an unknown needs an explanation")

    return report


def validate_decision(decision, analysis=None, plan=None):
    """Return a report for an ArchitectureDecision."""
    report = SemanticsReport()
    if not isinstance(decision, dict):
        report.error("schema.decision_type", "$", "the decision must be a JSON object")
        return report

    if decision.get("decision_version") not in DECISION_VERSIONS:
        report.error(
            "schema.version", "$.decision_version", f"unsupported decision_version {decision.get('decision_version')!r}"
        )
    for key in REQUIRED_DECISION_KEYS:
        if key not in decision:
            report.error("schema.missing_key", f"$.{key}", f"required key '{key}' is missing")

    architecture = decision.get("architecture")
    state = decision.get("decision_state")
    if architecture not in ("frontend_only", "full_stack"):
        report.error("decision.architecture", "$.architecture", f"unknown architecture {architecture!r}")
    if state not in ("decided", "provisional", "needs_user_input"):
        report.error("decision.state", "$.decision_state", f"unknown decision state {state!r}")

    # --- generation gating (fail closed) ---------------------------------
    # A blocked or provisional decision must not carry an executable route, and
    # a decided one must. This is the invariant that stops "frontend_only" from
    # being read as permission to build.
    route = decision.get("generation_route")
    executable = decision.get("executable")
    if not isinstance(executable, bool):
        report.error("decision.executable_type", "$.executable", "executable must be true or false")
    if route is None:
        route = ""
    if not isinstance(route, str):
        report.error("decision.route_type", "$.generation_route", "generation_route must be a string")
        route = ""
    if route and route not in EXECUTABLE_ROUTES:
        report.error("decision.route_unknown", "$.generation_route", f"unknown generation route {route!r}")
    if executable is True and not route:
        report.error(
            "decision.executable_without_route", "$.executable", "an executable decision needs a generation route"
        )

    if state == "needs_user_input":
        if route:
            report.error(
                "decision.blocked_route",
                "$.generation_route",
                "a blocked decision must not expose a generation route",
            )
        if executable is not False:
            report.error("decision.blocked_executable", "$.executable", "a blocked decision must not be executable")
        if not decision.get("generation_conditions"):
            report.error(
                "decision.blocked_conditions",
                "$.generation_conditions",
                "a blocked decision must state what would unblock it",
            )
    if state == "provisional":
        if route:
            report.error(
                "decision.provisional_route",
                "$.generation_route",
                "a provisional decision is not executable; it must not expose a generation route",
            )
        if executable is not False:
            report.error(
                "decision.provisional_executable",
                "$.executable",
                "a provisional decision needs an explicit acknowledgement before it may generate",
            )
        if not decision.get("generation_conditions"):
            report.error(
                "decision.provisional_conditions",
                "$.generation_conditions",
                "a provisional decision must state its conditions",
            )
    if state == "decided":
        if executable is not True:
            report.error("decision.decided_not_executable", "$.executable", "a decided decision must be executable")
        decided_route = "full_stack_website" if architecture == "full_stack" else "static_reconstruction"
        if route != decided_route:
            report.error(
                "decision.generation_route",
                "$.generation_route",
                f"architecture {architecture!r} must route to {decided_route!r}",
            )

    scope = decision.get("backend_scope") or {}
    resources = scope.get("resources") or []
    if architecture == "full_stack":
        if not resources:
            report.error("scope.empty", "$.backend_scope.resources", "a full-stack decision must bound its resources")
        if not scope.get("bounded"):
            report.error("scope.unbounded", "$.backend_scope.bounded", "a full-stack scope must be bounded")
    else:
        if resources:
            report.error(
                "scope.static_with_resources",
                "$.backend_scope.resources",
                "a frontend-only decision cannot propose database resources",
            )
    for position, resource in enumerate(resources):
        if not NAME_RE.match(str(resource)):
            report.error(
                "scope.resource_name",
                f"$.backend_scope.resources[{position}]",
                f"{resource!r} is not a resource-compatible name",
            )

    # A write operation must name a resource this decision already bounds, and
    # a verb the contract understands.
    resource_names = {str(resource) for resource in resources}
    for position, operation in enumerate(scope.get("write_operations") or []):
        text = str(operation)
        resource, _, verb = text.partition(".")
        if verb not in WRITE_OPERATIONS or resource not in resource_names:
            report.error(
                "scope.write_operation",
                f"$.backend_scope.write_operations[{position}]",
                f"{text!r} is not '<bounded resource>.<create|edit|delete>'",
            )

    excluded_capabilities = decision.get("excluded_capabilities")
    if not isinstance(excluded_capabilities, list):
        report.error(
            "scope.excluded_capabilities_type",
            "$.excluded_capabilities",
            "excluded_capabilities must be a list of capability ids",
        )
        excluded_capabilities = []
    unknown_excluded = sorted(
        str(item) for item in excluded_capabilities if str(item) not in catalogue.CAPABILITY_KIND
    )
    if unknown_excluded:
        report.error(
            "scope.excluded_capabilities_unknown",
            "$.excluded_capabilities",
            f"unknown capability {', '.join(unknown_excluded)}",
        )

    required = decision.get("required_capabilities") or []
    if state == "needs_user_input":
        if architecture != "frontend_only":
            report.error(
                "decision.blocked_architecture",
                "$.architecture",
                "a blocked decision cannot also declare a backend",
            )
        if required:
            report.error(
                "decision.blocked_requires",
                "$.required_capabilities",
                "a blocked decision cannot require capabilities",
            )
        if not str(decision.get("blocking_reason") or "").strip():
            report.error(
                "decision.blocked_reason", "$.blocking_reason", "a blocked decision must say what it is waiting for"
            )
    if state == "provisional" and architecture != "frontend_only":
        report.error(
            "decision.provisional_architecture",
            "$.architecture",
            "a provisional decision is a frontend-only fallback",
        )

    index = (analysis or {}).get("evidence_index") or {}
    _check_evidence(
        decision.get("evidence") or [],
        "$.evidence",
        report,
        _declared_pages(plan),
        index,
    )

    # --- against the analysis --------------------------------------------
    if analysis is not None:
        capabilities = {item["id"]: item for item in analysis.get("capabilities") or []}
        for capability_id in required:
            item = capabilities.get(capability_id)
            if item is None:
                report.error(
                    "required.unknown_capability",
                    "$.required_capabilities",
                    f"{capability_id!r} is not a finding in this analysis",
                )
                continue
            if item.get("classification") == classify.UNKNOWN_UNSUPPORTED:
                report.error(
                    "required.unsupported_capability",
                    "$.required_capabilities",
                    f"{capability_id!r} is UNKNOWN_UNSUPPORTED and cannot be required",
                )
            if item.get("classification") == classify.ESSENTIAL_PRODUCT_REQUIREMENT:
                if item.get("assumption_status") != "approved":
                    report.error(
                        "required.unapproved_requirement",
                        "$.required_capabilities",
                        f"{capability_id!r} is not approved, so it cannot authorise a backend",
                    )
        if architecture == "full_stack":
            for capability_id in required:
                item = capabilities.get(capability_id) or {}
                if item.get("classification") == classify.STRONGLY_INFERRED:
                    report.error(
                        "required.inference_only",
                        "$.required_capabilities",
                        f"{capability_id!r} is only inferred and cannot bound a backend by itself",
                    )

            # Scope must be exactly what the authorised capabilities own. An
            # approval cannot widen it, and no resource may appear without a
            # capability that owns it.
            writable = [
                entity
                for entity in analysis.get("entities") or []
                if any((entity.get("write_evidence") or {}).values())
            ]
            allowed_resources = expected_resources(required, writable)
            extra = sorted(resource_names - set(allowed_resources))
            if extra:
                report.error(
                    "scope.resource_unauthorised",
                    "$.backend_scope.resources",
                    f"resource(s) {', '.join(extra)} are not owned by a required capability",
                )
            missing = sorted(set(allowed_resources) - resource_names)
            if missing:
                report.error(
                    "scope.resource_missing",
                    "$.backend_scope.resources",
                    f"required capability resource(s) {', '.join(missing)} are missing from the scope",
                )

            approved_without_scope = sorted(
                capability_id
                for capability_id, item in capabilities.items()
                if item.get("assumption_status") == "approved" and capability_id not in required
            )
            if approved_without_scope:
                report.error(
                    "scope.approved_outside_scope",
                    "$.required_capabilities",
                    "approved capability(ies) "
                    + ", ".join(approved_without_scope)
                    + " are not part of the declared scope",
                )
            contradictory = sorted(
                set(str(item) for item in excluded_capabilities)
                & {cid for cid, item in capabilities.items() if item.get("assumption_status") == "approved"}
            )
            if contradictory:
                report.error(
                    "scope.excluded_but_approved",
                    "$.excluded_capabilities",
                    "capability(ies) "
                    + ", ".join(contradictory)
                    + " are excluded and approved at the same time",
                )
        else:
            if excluded_capabilities:
                report.error(
                    "scope.static_with_exclusions",
                    "$.excluded_capabilities",
                    "a frontend-only decision generates nothing, so it excludes nothing",
                )
    return report
