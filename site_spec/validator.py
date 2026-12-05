"""Validate a WebsiteSpec independently of the builder that produced it.

The validator takes a plain dict -- it never imports the builder's private state,
so a spec that was hand-edited, truncated or fabricated is judged on its own
contents. Every issue carries a JSON path, a stable code and a message that says
what to fix, because "invalid spec" is not an error message.

The rule that matters most is ``provenance.inconsistent``: the declared
``provenance_summary`` is recounted from the spec itself, so a specification
cannot claim more observed facts (or fewer inferred ones) than it contains.
"""

from dataclasses import dataclass, field

from site_inspection.model import (
    BASIS_INFERRED,
    BASIS_OBSERVED,
    BASIS_UNKNOWN,
    EVIDENCE_KINDS,
    walk_facts,
)
from site_inspection.urls import UrlRejected, canonicalize, is_binary_destination

from core.domain import NAME_RE, RESERVED_FIELD_NAMES, SCALAR_TYPES
from site_spec.normalize import path_of

SUPPORTED_VERSIONS = ("1.0",)

REQUIRED_KEYS = (
    "spec_version",
    "source",
    "limits",
    "identity",
    "pages",
    "information_architecture",
    "components",
    "design",
    "assets",
    "interactions",
    "analysis",
    "gaps",
    "provenance_summary",
)

ERROR = "error"
WARNING = "warning"

# An entity may describe what was seen; it may not describe what the backend is
# allowed to do. These keys are the operation/permission vocabulary of later
# phases, and a specification that declares any of them is claiming a capability
# no inspection can establish.
ENTITY_CLAIM_KEYS = (
    "operations",
    "write_routes",
    "api_routes",
    "endpoints",
    "permissions",
    "access",
    "access_model",
    "capabilities",
)
CRUD_EVIDENCE_KEYS = ("list", "create", "edit", "delete")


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
class ValidationReport:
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

    def to_dict(self, spec=None):
        payload = {
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [issue.to_dict() for issue in self.sorted_issues()],
        }
        if spec is not None:
            payload["spec_version"] = spec.get("spec_version", "")
            payload["reconstruction_id"] = spec.get("reconstruction_id", "")
        return payload

    def sorted_issues(self):
        return sorted(self.issues, key=lambda issue: (issue.path, issue.code, issue.message))

    def summary(self):
        codes = {}
        for issue in self.issues:
            codes[issue.code] = codes.get(issue.code, 0) + 1
        return dict(sorted(codes.items()))


def validate_spec(spec):
    """Return a :class:`ValidationReport`; never raises for a bad spec."""
    report = ValidationReport()
    if not isinstance(spec, dict):
        report.error("schema.type", "$", "the specification must be a JSON object")
        return report

    version = spec.get("spec_version")
    if version not in SUPPORTED_VERSIONS:
        report.error(
            "schema.version",
            "$.spec_version",
            f"unsupported spec_version {version!r}; supported: {', '.join(SUPPORTED_VERSIONS)}",
        )
    for key in REQUIRED_KEYS:
        if key not in spec:
            report.error("schema.missing_key", f"$.{key}", f"required key '{key}' is missing")

    pages = spec.get("pages")
    if not isinstance(pages, list) or not pages:
        report.error("schema.pages", "$.pages", "the specification must contain at least one page")
        pages = []

    page_ids = set()
    page_urls = set()
    page_by_id = {}
    for index, page in enumerate(pages):
        path = f"$.pages[{index}]"
        if not isinstance(page, dict):
            report.error("schema.page_type", path, "each page must be an object")
            continue
        page_id = str(page.get("id", ""))
        url = str(page.get("url", ""))
        if not page_id:
            report.error("page.missing_id", f"{path}.id", "every page needs a stable id")
        elif page_id in page_ids:
            report.error("page.duplicate_id", f"{path}.id", f"page id '{page_id}' is declared twice")
        elif not _valid_page_id(page_id):
            report.error(
                "page.invalid_id",
                f"{path}.id",
                f"page id '{page_id}' must match 'page-<lowercase-slug>' so it is stable and readable",
            )
        else:
            page_ids.add(page_id)
            page_by_id[page_id] = page
        if not url:
            report.error("page.missing_url", f"{path}.url", "every page needs a URL")
        elif url in page_urls:
            report.error("page.duplicate_url", f"{path}.url", f"page URL '{url}' is declared twice")
        else:
            page_urls.add(url)
        if url and not _absolute_http(url):
            report.error("page.url_scheme", f"{path}.url", f"'{url}' is not an absolute http(s) URL")
        route = page.get("route")
        if url and route is not None and route != path_of(url):
            report.error(
                "page.route_mismatch",
                f"{path}.route",
                f"route {route!r} does not match the path of {url!r}",
            )
        if not isinstance(page.get("sections"), list):
            report.error("page.sections_type", f"{path}.sections", "sections must be a list")
        if not isinstance(page.get("forms"), list):
            report.error("page.forms_type", f"{path}.forms", "forms must be a list")

    source = spec.get("source") or {}
    origin = str(source.get("origin", ""))
    allowed_evidence_pages = set(page_urls)
    for key in ("url", "final_url"):
        if source.get(key):
            allowed_evidence_pages.add(str(source[key]))
    if origin:
        for index, page in enumerate(pages):
            if not isinstance(page, dict):
                continue
            url = str(page.get("url", ""))
            if url and _absolute_http(url) and not url.startswith(origin.rstrip("/")):
                report.warn(
                    "page.foreign_origin",
                    f"$.pages[{index}].url",
                    f"'{url}' is outside the inspected origin '{origin}'",
                )

    # --- hierarchy ------------------------------------------------------
    for index, page in enumerate(pages):
        if not isinstance(page, dict):
            continue
        parent = page.get("parent_id")
        path = f"$.pages[{index}].parent_id"
        if parent in (None, ""):
            continue
        if parent not in page_ids:
            report.error("ref.parent_unknown", path, f"parent page '{parent}' is not declared")
            continue
        if parent == page.get("id"):
            report.error("hierarchy.self_parent", path, "a page cannot be its own parent")
            continue
        seen = {page.get("id")}
        current = parent
        while current:
            if current in seen:
                report.error("hierarchy.cycle", path, f"parent chain cycles through '{current}'")
                break
            seen.add(current)
            current = (page_by_id.get(current) or {}).get("parent_id")
        parent_page = page_by_id.get(parent) or {}
        if int(parent_page.get("depth", 0)) > int(page.get("depth", 0)):
            report.warn(
                "hierarchy.depth_order",
                path,
                f"parent '{parent}' has depth {parent_page.get('depth')} deeper than the child's {page.get('depth')}",
            )

    # --- components -----------------------------------------------------
    components = spec.get("components")
    component_ids = set()
    if isinstance(components, list):
        for index, component in enumerate(components):
            path = f"$.components[{index}]"
            if not isinstance(component, dict):
                report.error("component.type", path, "each component must be an object")
                continue
            component_id = str(component.get("id", ""))
            if not component_id:
                report.error("component.missing_id", f"{path}.id", "every component needs an id")
            elif component_id in component_ids:
                report.error("component.duplicate_id", f"{path}.id", f"component '{component_id}' is declared twice")
            else:
                component_ids.add(component_id)
            appears_on = component.get("appears_on") or []
            if not isinstance(appears_on, list) or not appears_on:
                report.error("component.appears_on", f"{path}.appears_on", "a component must appear on at least one page")
                continue
            for position, page_id in enumerate(appears_on):
                if page_id not in page_ids:
                    report.error(
                        "ref.component_page_unknown",
                        f"{path}.appears_on[{position}]",
                        f"page '{page_id}' is not declared",
                    )
            if len(set(appears_on)) != len(appears_on):
                report.error("component.duplicate_page", f"{path}.appears_on", "a page is listed twice")
    else:
        report.error("schema.components_type", "$.components", "components must be a list")

    for index, page in enumerate(pages):
        if not isinstance(page, dict):
            continue
        for position, component_id in enumerate(page.get("components") or []):
            if component_id not in component_ids:
                report.error(
                    "ref.component_unknown",
                    f"$.pages[{index}].components[{position}]",
                    f"component '{component_id}' is not declared",
                )

    # --- navigation -----------------------------------------------------
    architecture = spec.get("information_architecture") or {}
    for key in ("primary_nav", "footer_nav"):
        items = architecture.get(key)
        if items is None:
            report.error("nav.missing", f"$.information_architecture.{key}", f"'{key}' is required")
            continue
        if not isinstance(items, list):
            report.error("nav.type", f"$.information_architecture.{key}", f"'{key}' must be a list")
            continue
        for position, item in enumerate(items):
            path = f"$.information_architecture.{key}[{position}]"
            if not isinstance(item, dict):
                report.error("nav.item_type", path, "a navigation item must be an object")
                continue
            target = str(item.get("target", ""))
            if not target:
                report.error("nav.missing_target", f"{path}.target", "a navigation item needs a target")
            if not item.get("evidence"):
                report.error("nav.item_without_evidence", f"{path}.evidence", "an observed navigation item needs evidence")
            page_id = item.get("target_page_id") or ""
            if item.get("resolved") and page_id not in page_ids:
                report.error(
                    "nav.unknown_page_id",
                    f"{path}.target_page_id",
                    f"'{page_id}' is marked resolved but is not a declared page",
                )
            # A link to a file (.exe, .pdf, .tar.xz) is not a missing page: it is a
            # destination the specification was never going to contain.
            is_file = is_binary_destination(target)
            if not item.get("resolved") and not is_file and _is_internal_target(target, source):
                if not _covered_by_gap(spec, target):
                    report.warn(
                        "nav.unresolved_internal_target",
                        f"{path}.target",
                        f"internal target '{target}' is neither a page nor recorded in gaps",
                    )

    if "route_tree" in architecture and not isinstance(architecture["route_tree"], dict):
        report.error("nav.route_tree", "$.information_architecture.route_tree", "route_tree must be an object")

    # --- forms ----------------------------------------------------------
    for index, page in enumerate(pages):
        if not isinstance(page, dict):
            continue
        for position, form in enumerate(page.get("forms") or []):
            path = f"$.pages[{index}].forms[{position}]"
            if not isinstance(form, dict):
                report.error("form.type", path, "each form must be an object")
                continue
            controls = form.get("controls")
            if not isinstance(controls, list):
                report.error("form.controls_type", f"{path}.controls", "controls must be a list")
                continue
            declared = form.get("control_count")
            if isinstance(declared, int) and declared != len(controls):
                report.error(
                    "form.control_count_mismatch",
                    f"{path}.control_count",
                    f"control_count {declared} does not match {len(controls)} controls",
                )
            if not controls:
                report.warn("form.empty", path, "the form declares no controls")
            for control_position, control in enumerate(controls):
                control_path = f"{path}.controls[{control_position}]"
                if not isinstance(control, dict):
                    report.error("form.control_type", control_path, "a control must be an object")
                    continue
                if not control.get("tag"):
                    report.error("form.control_tag", f"{control_path}.tag", "a control needs a tag")
                if control.get("tag") == "select" and not control.get("options"):
                    report.error(
                        "form.select_without_options",
                        f"{control_path}.options",
                        "a select control must record its options",
                    )
            page_id = form.get("page_id")
            if page_id and page_id not in page_ids:
                report.error("form.page_unknown", f"{path}.page_id", f"page '{page_id}' is not declared")
            if form.get("method") and str(form["method"]).upper() not in ("GET", "POST", "DIALOG"):
                report.warn(
                    "form.unusual_method",
                    f"{path}.method",
                    f"method {form['method']!r} is unusual for a form",
                )

    # --- entities -------------------------------------------------------
    _validate_entities(spec, report, page_ids, allowed_evidence_pages)

    # --- facts and evidence --------------------------------------------
    evidence_pages_seen = set()
    for raw_path, item in walk_facts(spec):
        # walk_facts yields paths relative to the root ("pages[0].title"); every
        # other rule in this file reports "$.pages[0].title", and a report where the
        # same fact is addressed two ways is not actionable.
        path = raw_path if raw_path.startswith("$") else f"$.{raw_path}" if raw_path else "$"
        basis = item.get("basis")
        if basis not in (BASIS_OBSERVED, BASIS_INFERRED, BASIS_UNKNOWN):
            report.error("fact.basis", path, f"unknown basis {basis!r}")
            continue
        if basis == BASIS_OBSERVED and not item.get("evidence"):
            report.error("fact.observed_without_evidence", path, "an observed fact must carry evidence")
        if basis == BASIS_INFERRED:
            confidence = item.get("confidence")
            if confidence is None:
                report.error("fact.inferred_without_confidence", path, "an inferred fact must state a confidence")
            elif not isinstance(confidence, (int, float)) or not 0.0 <= float(confidence) <= 1.0:
                report.error("fact.confidence_range", path, f"confidence {confidence!r} is outside 0..1")
        _check_evidence_refs(item.get("evidence"), f"{path}.evidence", report, allowed_evidence_pages, evidence_pages_seen)

    # --- assets ---------------------------------------------------------
    assets = spec.get("assets") or {}
    for key in ("images", "stylesheets", "icons", "fonts"):
        entries = assets.get(key)
        if entries is None:
            report.error("asset.missing", f"$.assets.{key}", f"'{key}' is required")
            continue
        if not isinstance(entries, list):
            report.error("asset.type", f"$.assets.{key}", f"'{key}' must be a list")
            continue
        seen_urls = set()
        for position, entry in enumerate(entries):
            path = f"$.assets.{key}[{position}]"
            if not isinstance(entry, dict):
                report.error("asset.entry_type", path, "an asset entry must be an object")
                continue
            url = str(entry.get("url", ""))
            if not url:
                report.error("asset.missing_url", f"{path}.url", "an asset entry needs a URL")
                continue
            if url in seen_urls:
                report.error("asset.duplicate", f"{path}.url", f"'{url}' is listed twice")
            seen_urls.add(url)
            for page_id in entry.get("source_pages") or []:
                if page_id not in page_ids:
                    report.error(
                        "asset.unknown_page",
                        f"{path}.source_pages",
                        f"page '{page_id}' is not declared",
                    )

    # --- explicit unknowns and coverage ---------------------------------
    interactions = spec.get("interactions") or {}
    unobserved = interactions.get("unobserved")
    if not isinstance(unobserved, list) or not unobserved:
        report.error(
            "unknown.not_recorded",
            "$.interactions.unobserved",
            "unobserved behaviour must be stated explicitly, not left implicit",
        )

    coverage = (spec.get("analysis") or {}).get("coverage") or {}
    limits = spec.get("limits") or {}
    gaps = spec.get("gaps") or []
    if coverage.get("pages_failed") and not any(gap.get("reason") == "page_failed" for gap in gaps if isinstance(gap, dict)):
        report.error(
            "coverage.page_failure_unrecorded",
            "$.gaps",
            "a page failed inspection but no gap records it",
        )
    if limits.get("limits_hit") and not gaps:
        report.error(
            "coverage.partial_unrecorded",
            "$.gaps",
            "inspection limits were hit but the specification records no gap",
        )
    if limits.get("limits_hit"):
        report.warn(
            "coverage.limited",
            "$.limits.limits_hit",
            "the inspection stopped at its limits: " + ", ".join(str(item) for item in limits["limits_hit"]),
        )
    if coverage.get("blocked_requests"):
        report.warn(
            "coverage.blocked_requests",
            "$.analysis.coverage.blocked_requests",
            f"{coverage['blocked_requests']} request(s) were refused by the address policy",
        )
    for position, gap in enumerate(gaps):
        if not isinstance(gap, dict):
            report.error("gap.type", f"$.gaps[{position}]", "a gap must be an object")
            continue
        if not gap.get("reason"):
            report.error("gap.missing_reason", f"$.gaps[{position}].reason", "a gap needs a machine-readable reason")

    # --- duplicates and conflicts ---------------------------------------
    analysis_block = spec.get("analysis") or {}
    for position, group in enumerate(analysis_block.get("duplicate_groups") or []):
        for page_position, page_id in enumerate(group.get("page_ids") or []):
            if page_id not in page_ids:
                report.error(
                    "ref.duplicate_group_unknown_page",
                    f"$.analysis.duplicate_groups[{position}].page_ids[{page_position}]",
                    f"page '{page_id}' is not declared",
                )
    for position, conflict in enumerate(analysis_block.get("conflicts") or []):
        for observation_position, observation in enumerate(conflict.get("observations") or []):
            page_id = observation.get("page_id")
            if page_id and page_id not in page_ids:
                report.error(
                    "ref.conflict_unknown_page",
                    f"$.analysis.conflicts[{position}].observations[{observation_position}].page_id",
                    f"page '{page_id}' is not declared",
                )

    # --- provenance cannot be overstated --------------------------------
    declared = spec.get("provenance_summary") or {}
    counted = _recount(spec)
    if declared:
        for key in ("observed_fields", "inferred_fields", "unknown_fields"):
            if declared.get(key) != counted[key]:
                report.error(
                    "provenance.inconsistent",
                    f"$.provenance_summary.{key}",
                    f"declared {declared.get(key)!r} but the specification contains {counted[key]}",
                )
    else:
        report.error("provenance.missing", "$.provenance_summary", "provenance counts are required")

    if not evidence_pages_seen:
        report.warn("evidence.none", "$", "the specification cites no evidence at all")

    return report


# --------------------------------------------------------------------- helpers
def _check_evidence_refs(entries, path, report, allowed_pages, seen=None):
    """Validate evidence references: known kind, non-empty ref, declared page."""
    for position, ref in enumerate(entries or []):
        ref_path = f"{path}[{position}]"
        if not isinstance(ref, dict):
            report.error("evidence.type", ref_path, "evidence must be an object")
            continue
        kind = ref.get("kind")
        if kind not in EVIDENCE_KINDS:
            report.error("evidence.unknown_kind", f"{ref_path}.kind", f"unknown evidence kind {kind!r}")
        if not str(ref.get("ref", "")).strip():
            report.error("evidence.empty_ref", f"{ref_path}.ref", "evidence needs a non-empty ref")
        page = ref.get("page")
        if page:
            if seen is not None:
                seen.add(page)
            if page not in allowed_pages:
                report.error(
                    "evidence.unknown_page",
                    f"{ref_path}.page",
                    f"evidence names page '{page}', which is not in this specification",
                )


def _validate_entities(spec, report, page_ids, allowed_evidence_pages):
    """Validate inferred entities and the provenance of every field.

    Four rules matter here, and each is an error rather than a warning because a
    specification is the artifact a later phase trusts:

    * every field says how it is known, and an observed field cites evidence that
      still resolves to a declared page -- a field with no provenance is a
      fabricated column;
    * field names and types are inside the project's resource contract;
    * a write operation or a permission is never claimed, because no inspection
      observes one (an authoring form is an affordance, not an operation);
    * entity and field identifiers are unique.

    An unsupported field *type* is reported as a warning, not an error: the plan
    boundary is where a type becomes a column, and it rejects one there
    (``resource.field_unknown_type``). Refusing the whole specification instead
    would discard the page inventory this artifact exists to carry.

    ``entities`` is optional so that artifacts written before this phase keep
    validating; when present, it is judged in full.
    """
    entities = spec.get("entities")
    if entities is None:
        return
    if not isinstance(entities, list):
        report.error("schema.entities_type", "$.entities", "entities must be a list")
        return

    names = set()
    identifiers = set()
    for index, entity in enumerate(entities):
        path = f"$.entities[{index}]"
        if not isinstance(entity, dict):
            report.error("entity.type", path, "an entity must be an object")
            continue

        name = str(entity.get("name", ""))
        if not NAME_RE.match(name):
            report.error("entity.name", f"{path}.name", f"{name!r} is not a resource-compatible name")
        elif name in names:
            report.error("entity.duplicate_name", f"{path}.name", f"entity {name!r} is declared twice")
        else:
            names.add(name)

        entity_id = entity.get("id")
        if entity_id is not None:
            if not str(entity_id).strip():
                report.error("entity.id", f"{path}.id", "an entity id, when declared, must not be empty")
            elif entity_id in identifiers:
                report.error("entity.duplicate_id", f"{path}.id", f"entity id {entity_id!r} is declared twice")
            else:
                identifiers.add(entity_id)

        for key in ENTITY_CLAIM_KEYS:
            if key in entity:
                report.error(
                    "entity.operation_claim",
                    f"{path}.{key}",
                    f"'{key}' is an operation or permission claim; only an approved operation "
                    "yields a write route, and no phase has approved one",
                )

        basis = entity.get("basis")
        if basis is not None:
            _check_stated_basis(entity, path, report)

        write_evidence = entity.get("write_evidence")
        if isinstance(write_evidence, dict) and any(bool(value) for value in write_evidence.values()):
            report.error(
                "entity.write_operation_unsupported",
                f"{path}.write_evidence",
                "a confirmed write operation cannot be declared from inspection evidence: an "
                "observed form is an affordance, and only an exercised, approved operation may "
                "claim one",
            )
        crud = entity.get("crud_evidence")
        if crud is not None:
            if not isinstance(crud, dict):
                report.error("entity.crud_evidence", f"{path}.crud_evidence", "crud_evidence must be an object")
            else:
                for key, value in sorted(crud.items()):
                    if key not in CRUD_EVIDENCE_KEYS:
                        report.error(
                            "entity.crud_evidence",
                            f"{path}.crud_evidence.{key}",
                            f"unknown crud evidence key {key!r}",
                        )
                    elif not isinstance(value, bool):
                        report.error(
                            "entity.crud_evidence",
                            f"{path}.crud_evidence.{key}",
                            "crud evidence values must be booleans",
                        )

        page_refs = entity.get("page_ids")
        if page_refs is not None:
            if not isinstance(page_refs, list):
                report.error("entity.page_ids", f"{path}.page_ids", "page_ids must be a list")
            else:
                for position, page_id in enumerate(page_refs):
                    if page_id not in page_ids:
                        report.error(
                            "ref.entity_page_unknown",
                            f"{path}.page_ids[{position}]",
                            f"page '{page_id}' is not declared",
                        )

        _check_evidence_refs(
            entity.get("evidence"), f"{path}.evidence", report, allowed_evidence_pages
        )

        fields = entity.get("fields")
        if not isinstance(fields, list):
            report.error("entity.fields_type", f"{path}.fields", "fields must be a list")
            continue
        field_names = set()
        for position, spec_field in enumerate(fields):
            field_path = f"{path}.fields[{position}]"
            if not isinstance(spec_field, dict):
                report.error("entity.field_type", field_path, "a field must be an object")
                continue
            field_name = str(spec_field.get("name", ""))
            if not NAME_RE.match(field_name) or field_name in RESERVED_FIELD_NAMES:
                report.error(
                    "entity.field_name",
                    f"{field_path}.name",
                    f"{field_name!r} is not a usable resource field name",
                )
            elif field_name in field_names:
                report.error(
                    "entity.duplicate_field", f"{field_path}.name", f"field {field_name!r} is declared twice"
                )
            else:
                field_names.add(field_name)

            field_type = str(spec_field.get("type", ""))
            if field_type not in SCALAR_TYPES:
                report.warn(
                    "entity.field_type_unsupported",
                    f"{field_path}.type",
                    f"type {field_type!r} is not a supported field type; it will not become a "
                    "column and the plan records why it was dropped",
                )

            if "basis" not in spec_field:
                report.error(
                    "entity.field_basis",
                    field_path,
                    "a field must state its basis; a field with no provenance is a fabricated column",
                )
            else:
                _check_stated_basis(spec_field, field_path, report)
            _check_evidence_refs(
                spec_field.get("evidence"), f"{field_path}.evidence", report, allowed_evidence_pages
            )


def _check_stated_basis(entry, path, report):
    """A ``{basis, confidence, evidence}`` entry, checked as a fact is."""
    basis = entry.get("basis")
    if basis not in (BASIS_OBSERVED, BASIS_INFERRED, BASIS_UNKNOWN):
        report.error("entity.basis", f"{path}.basis", f"unknown basis {basis!r}")
        return
    if basis == BASIS_OBSERVED and not entry.get("evidence"):
        report.error(
            "entity.observed_without_evidence",
            f"{path}.evidence",
            "an observed value must carry the evidence that recorded it",
        )
    if basis == BASIS_INFERRED:
        confidence = entry.get("confidence")
        if confidence is None:
            report.error("entity.inferred_without_confidence", f"{path}.confidence", "an inferred value must state a confidence")
        elif not isinstance(confidence, (int, float)) or not 0.0 <= float(confidence) <= 1.0:
            report.error("entity.confidence_range", f"{path}.confidence", f"confidence {confidence!r} is outside 0..1")


def _valid_page_id(page_id):
    if not page_id.startswith("page-"):
        return False
    rest = page_id[len("page-") :]
    if not rest:
        return False
    return all(character.islower() or character.isdigit() or character == "-" for character in rest)


def _absolute_http(url):
    return url.startswith("http://") or url.startswith("https://")


def _is_internal_target(target, source):
    """A navigation target is internal as a route or as a URL on the spec's origin.

    The builder writes same-origin links as routes (the schema's ``"/docs/"``
    form) and cross-origin links as absolute URLs, so both spellings are internal
    only for the origin the spec declares. Anything else is external and is not
    the validator's business: we never fetched it, so we cannot call it broken.
    """
    if target.startswith("/") and not target.startswith("//"):
        return True
    origin = str(source.get("origin", ""))
    return bool(origin) and target.startswith(origin)


def _covered_by_gap(spec, target):
    """True when the inspection recorded a gap for this exact destination.

    ``gaps[].scope`` is a URL for skipped pages and ``page-<id>:<field>`` for an
    unavailable field, so a route target has to be compared by route, not by
    string equality with the absolute URL the gap recorded.
    """
    origin = str((spec.get("source") or {}).get("origin", ""))
    wanted_route = path_of(target)
    try:
        canonical = canonicalize(target if target.startswith("http") else origin + target)
    except UrlRejected:
        canonical = ""
    for gap in spec.get("gaps") or []:
        scope = str((gap or {}).get("scope", ""))
        if not scope:
            continue
        if scope == target or (canonical and scope == canonical):
            return True
        if scope.startswith("page-"):
            field = scope.split(":", 1)[-1]
            if canonical and field and canonical.endswith(field):
                return True
            continue
        if path_of(scope) == wanted_route:
            return True
    return False


def _recount(spec):
    observed = inferred = unknown = with_evidence = 0
    for _, item in walk_facts(spec):
        basis = item.get("basis")
        if basis == BASIS_OBSERVED:
            observed += 1
            if item.get("evidence"):
                with_evidence += 1
        elif basis == BASIS_INFERRED:
            inferred += 1
        else:
            unknown += 1
    total = observed + inferred + unknown
    return {
        "observed_fields": observed,
        "inferred_fields": inferred,
        "unknown_fields": unknown,
        "fields_with_evidence": with_evidence,
        "evidence_ratio": round(with_evidence / observed, 3) if observed else 0.0,
        "inferred_ratio": round(inferred / total, 3) if total else 0.0,
    }
