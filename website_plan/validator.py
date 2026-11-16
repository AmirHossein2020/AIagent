"""Validate a WebsitePlan on its own contents, independently of the adapter.

The properties worth defending here are the ones that make a plan trustworthy as
*planning* input rather than as prose:

* every page the specification declared is still in the plan, with the same id and
  route (a plan that silently drops a page is a plan for a different website);
* routes are absolute, unique, and every one names a declared page;
* every navigation destination is either resolved to a declared route or listed as
  unresolved -- never quietly missing;
* database resources are a *subset* of the specification's entities and never
  collide with pages; nothing undeclared is introduced;
* observed and inferred information stay distinguishable, and unobserved behaviour
  is not promoted into a capability.

Like Phase 3's validator, every issue carries a ``$.`` JSON path, a stable code and
a message that says what to fix.
"""

from dataclasses import dataclass, field

from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED, BASIS_UNKNOWN, EVIDENCE_KINDS
from core.domain import NAME_RE, RESERVED_FIELD_NAMES, SCALAR_TYPES, snake

PLAN_VERSIONS = ("1.0",)
PROJECT_TYPES = ("frontend_only", "full_stack")

REQUIRED_KEYS = (
    "plan_version",
    "source",
    "project",
    "pages",
    "routes",
    "navigation",
    "components",
    "design",
    "assets",
    "resources",
    "resource_evidence",
    "unknowns",
    "capabilities",
)

ERROR = "error"
WARNING = "warning"


@dataclass
class PlanIssue:
    severity: str
    code: str
    path: str
    message: str

    def to_dict(self):
        return {"severity": self.severity, "code": self.code, "path": self.path, "message": self.message}


@dataclass
class PlanReport:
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
        self.issues.append(PlanIssue(ERROR, code, path, message))

    def warn(self, code, path, message):
        self.issues.append(PlanIssue(WARNING, code, path, message))

    def sorted_issues(self):
        return sorted(self.issues, key=lambda issue: (issue.path, issue.code, issue.message))

    def summary(self):
        codes = {}
        for issue in self.issues:
            codes[issue.code] = codes.get(issue.code, 0) + 1
        return dict(sorted(codes.items()))

    def to_dict(self, plan=None):
        payload = {
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [issue.to_dict() for issue in self.sorted_issues()],
        }
        if plan is not None:
            payload["plan_version"] = plan.get("plan_version", "")
            payload["plan_id"] = (plan.get("source") or {}).get("plan_id", "")
        return payload


def _basis_ok(entry, path, report, require_evidence=True):
    """Check a ``{value, basis, ...}`` entry: known basis, evidence when observed."""
    if not isinstance(entry, dict) or "basis" not in entry:
        report.error("provenance.missing_basis", path, "every value must declare its basis")
        return
    basis = entry.get("basis")
    if basis not in (BASIS_OBSERVED, BASIS_INFERRED, BASIS_UNKNOWN):
        report.error("provenance.basis", path, f"unknown basis {basis!r}")
        return
    if basis == BASIS_OBSERVED and require_evidence and not entry.get("evidence"):
        report.error("provenance.observed_without_evidence", path, "an observed value must carry evidence")
    if basis == BASIS_INFERRED:
        confidence = entry.get("confidence")
        if confidence is None:
            report.error("provenance.inferred_without_confidence", path, "an inferred value must state a confidence")
        elif not isinstance(confidence, (int, float)) or not 0.0 <= float(confidence) <= 1.0:
            report.error("provenance.confidence_range", path, f"confidence {confidence!r} is outside 0..1")


def _check_evidence(entries, path, declared_pages, declared_urls, report):
    for position, reference in enumerate(entries or []):
        ref_path = f"{path}[{position}]"
        if not isinstance(reference, dict):
            report.error("evidence.type", ref_path, "evidence must be an object")
            continue
        if reference.get("kind") not in EVIDENCE_KINDS:
            report.error("evidence.unknown_kind", f"{ref_path}.kind", f"unknown evidence kind {reference.get('kind')!r}")
        if not str(reference.get("ref", "")).strip():
            report.error("evidence.empty_ref", f"{ref_path}.ref", "evidence needs a non-empty ref")
        page = reference.get("page")
        if page and page not in declared_pages and page not in declared_urls:
            report.error("evidence.unknown_page", f"{ref_path}.page", f"evidence names page '{page}', which the plan does not declare")


def validate_plan(plan, spec=None):
    """Return a :class:`PlanReport` for ``plan``; never raises for a bad plan.

    When ``spec`` is provided, the plan is also checked *against* it: pages and
    entities are projections of the specification and may not exceed it.
    """
    report = PlanReport()
    if not isinstance(plan, dict):
        report.error("schema.plan_type", "$", "the plan must be a JSON object")
        return report

    if plan.get("plan_version") not in PLAN_VERSIONS:
        report.error("schema.version", "$.plan_version", f"unsupported plan_version {plan.get('plan_version')!r}")
    for key in REQUIRED_KEYS:
        if key not in plan:
            report.error("schema.missing_key", f"$.{key}", f"required key '{key}' is missing")

    pages = plan.get("pages")
    if not isinstance(pages, list) or not pages:
        report.error("schema.pages", "$.pages", "the plan must contain at least one page")
        pages = []

    page_ids, page_routes, page_urls = set(), {}, set()
    for index, page in enumerate(pages):
        path = f"$.pages[{index}]"
        if not isinstance(page, dict):
            report.error("page.type", path, "each page must be an object")
            continue
        page_id = str(page.get("id", ""))
        route = str(page.get("route", ""))
        url = str(page.get("url", ""))
        if not page_id:
            report.error("page.missing_id", f"{path}.id", "every page needs its specification page id")
        elif page_id in page_ids:
            report.error("page.duplicate_id", f"{path}.id", f"page id '{page_id}' is declared twice")
        else:
            page_ids.add(page_id)
        if not route:
            report.error("page.missing_route", f"{path}.route", "every page needs a route")
        elif not route.startswith("/"):
            report.error("page.invalid_route", f"{path}.route", f"route {route!r} must start with '/'")
        elif route in page_routes:
            report.error(
                "route.duplicate",
                f"{path}.route",
                f"route '{route}' is declared by both '{page_routes[route]}' and '{page_id}'",
            )
        else:
            page_routes[route] = page_id
        if not url.startswith(("http://", "https://")):
            report.error("page.url_scheme", f"{path}.url", f"'{url}' is not an absolute http(s) URL")
        else:
            page_urls.add(url)
        _basis_ok(page.get("title"), f"{path}.title", report)
        _basis_ok(page.get("purpose"), f"{path}.purpose", report)
        _basis_ok(page.get("layout"), f"{path}.layout", report)
        if page.get("parent_id") and page.get("parent_id") not in page_ids | {str(entry.get("id")) for entry in pages if isinstance(entry, dict)}:
            report.error("page.parent_unknown", f"{path}.parent_id", f"parent page '{page.get('parent_id')}' is not declared")
        for position, section in enumerate(page.get("sections") or []):
            _basis_ok(section.get("role"), f"{path}.sections[{position}].role", report)
        for position, form in enumerate(page.get("forms") or []):
            form_path = f"{path}.forms[{position}]"
            submission = form.get("submission") or {}
            # The single most important marker in this artifact: a form's
            # submission is unknown unless something actually submitted it.
            if submission.get("basis") != BASIS_UNKNOWN or submission.get("value") != "unobserved":
                report.error(
                    "unknown.promoted",
                    f"{form_path}.submission",
                    "form submission must stay unknown until it has been exercised",
                )
            if not form.get("controls") and not form.get("control_count"):
                report.warn("form.empty", form_path, "the form declares no controls")

    # --- routes -----------------------------------------------------------
    declared_by_page = {str(page.get("route", "")): str(page.get("id", "")) for page in pages if isinstance(page, dict)}
    routes = plan.get("routes")
    if isinstance(routes, list):
        seen = set()
        for index, route in enumerate(routes):
            path = f"$.routes[{index}]"
            if not isinstance(route, dict):
                report.error("route.type", path, "each route must be an object")
                continue
            value = str(route.get("path", ""))
            if not value.startswith("/"):
                report.error("route.invalid", f"{path}.path", f"route {value!r} must start with '/'")
            if value in seen:
                report.error("route.duplicate", f"{path}.path", f"route '{value}' is declared twice")
            seen.add(value)
            page_id = route.get("page_id")
            if page_id not in page_ids:
                report.error("route.unknown_page", f"{path}.page_id", f"page '{page_id}' is not declared")
            if declared_by_page.get(value) != page_id:
                report.error(
                    "route.page_mismatch",
                    f"{path}.path",
                    f"page '{page_id}' declares route '{declared_by_page.get(value, '<none>')}', not '{value}'",
                )
    else:
        report.error("schema.routes", "$.routes", "routes must be a list")

    # --- navigation -------------------------------------------------------
    navigation = plan.get("navigation") or {}
    unresolved = [str(item.get("target", "")) for item in navigation.get("unresolved") or [] if isinstance(item, dict)]
    for menu in ("primary", "footer"):
        items = navigation.get(menu)
        if not isinstance(items, list):
            report.error("nav.missing", f"$.navigation.{menu}", f"'{menu}' must be a list of navigation items")
            continue
        for position, item in enumerate(items):
            path = f"$.navigation.{menu}[{position}]"
            if not isinstance(item, dict):
                report.error("nav.item_type", path, "a navigation item must be an object")
                continue
            target = str(item.get("target", ""))
            if not target:
                report.error("nav.missing_target", f"{path}.target", "a navigation item needs a target")
            route = str(item.get("route", ""))
            page_id = item.get("page_id") or ""
            if item.get("resolved"):
                if page_id not in page_ids:
                    report.error("nav.unknown_page_id", f"{path}.page_id", f"'{page_id}' is marked resolved but is not a declared page")
                if route and route not in page_routes:
                    report.error("nav.route_unknown", f"{path}.route", f"route '{route}' is not declared")
                if route and page_routes.get(route) != page_id:
                    report.error(
                        "nav.route_page_mismatch",
                        f"{path}.route",
                        f"route '{route}' belongs to '{page_routes.get(route)}', not '{page_id}'",
                    )
            elif route and route in page_routes:
                # It is on our origin and it *is* a page: leaving it unresolved is
                # a plan defect, not an inspection limitation.
                report.error(
                    "nav.resolved_page_left_unresolved",
                    path,
                    f"'{target}' is the declared page '{page_routes[route]}' but is marked unresolved",
                )
            elif target and target not in unresolved:
                report.error(
                    "nav.unlisted_unresolved",
                    path,
                    f"internal target '{target}' is unresolved and not listed in $.navigation.unresolved",
                )

    # --- components -------------------------------------------------------
    component_ids = set()
    for index, component in enumerate(plan.get("components") or []):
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
        page_refs = component.get("page_ids") or []
        if not isinstance(page_refs, list) or not page_refs:
            report.error("component.pages", f"{path}.page_ids", "a component must appear on at least one page")
        for position, page_id in enumerate(page_refs if isinstance(page_refs, list) else []):
            if page_id not in page_ids:
                report.error("ref.component_page_unknown", f"{path}.page_ids[{position}]", f"page '{page_id}' is not declared")
        _check_evidence(component.get("evidence"), f"{path}.evidence", page_ids, page_urls, report)

    # --- assets and provenance -------------------------------------------
    assets = plan.get("assets") or {}
    for key in ("images", "stylesheets", "icons"):
        entries = assets.get(key)
        if not isinstance(entries, list):
            report.error("asset.missing", f"$.assets.{key}", f"'{key}' must be a list")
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
            elif url in seen_urls:
                report.error("asset.duplicate", f"{path}.url", f"'{url}' is listed twice")
            seen_urls.add(url)
            sources = entry.get("source_pages")
            if not sources:
                report.error(
                    "asset.missing_provenance",
                    f"{path}.source_pages",
                    "an asset reference must name the page(s) it was observed on",
                )
            for source_position, page_id in enumerate(sources or []):
                if page_id not in page_ids:
                    report.error(
                        "asset.unknown_source_page",
                        f"{path}.source_pages[{source_position}]",
                        f"asset provenance names page '{page_id}', which the plan does not declare",
                    )
            _check_evidence(entry.get("evidence"), f"{path}.evidence", page_ids, page_urls, report)

    # --- project type -----------------------------------------------------
    project = plan.get("project") or {}
    project_type = project.get("project_type")
    resources = plan.get("resources")
    if project_type not in PROJECT_TYPES:
        report.error("project.type", "$.project.project_type", f"unsupported project_type {project_type!r}")
    if not isinstance(resources, list):
        report.error("schema.resources", "$.resources", "resources must be a list")
        resources = []
    if project_type == "frontend_only" and resources:
        report.error(
            "project.type_inconsistent",
            "$.project.project_type",
            f"frontend_only cannot declare {len(resources)} database resource(s)",
        )
    if project_type == "full_stack" and not resources:
        report.error(
            "project.type_inconsistent",
            "$.project.project_type",
            "full_stack declares no database resource to serve",
        )
    _basis_ok(project.get("type_basis"), "$.project.type_basis", report, require_evidence=False)
    _basis_ok(project.get("title"), "$.project.title", report)
    _basis_ok(project.get("purpose"), "$.project.purpose", report)
    _basis_ok(project.get("language"), "$.project.language", report)
    if not str(project.get("name", "")).strip():
        report.error("project.name", "$.project.name", "the plan needs a project name")

    # --- resources are not pages -----------------------------------------
    resource_names = set()
    for index, resource in enumerate(resources):
        path = f"$.resources[{index}]"
        if not isinstance(resource, dict):
            report.error("resource.type", path, "each resource must be an object")
            continue
        name = str(resource.get("name", ""))
        if not NAME_RE.match(name):
            report.error("resource.name", f"{path}.name", f"'{name}' must be a snake_case resource name")
            continue
        if name in resource_names:
            report.error("resource.duplicate", f"{path}.name", f"resource '{name}' is declared twice")
        resource_names.add(name)
        if f"page-{name.replace('_', '-')}" in page_ids or f"/{name}/" in page_routes or f"/{name}" in page_routes:
            # A resource that collides with a page route means a page was turned
            # into a database table.
            report.error(
                "resource.page_collision",
                f"{path}.name",
                f"resource '{name}' collides with a declared page route; pages are not resources",
            )
        fields = resource.get("fields")
        if not isinstance(fields, list) or not fields:
            report.error("resource.no_fields", f"{path}.fields", "a resource needs at least one field")
            continue
        field_names = set()
        for position, spec_field in enumerate(fields):
            field_path = f"{path}.fields[{position}]"
            if not isinstance(spec_field, dict):
                report.error("resource.field_type", field_path, "a field must be an object")
                continue
            field_name = str(spec_field.get("name", ""))
            if not NAME_RE.match(field_name) or field_name in RESERVED_FIELD_NAMES:
                report.error("resource.field_name", f"{field_path}.name", f"'{field_name}' is not a usable field name")
            elif field_name in field_names:
                report.error("resource.duplicate_field", f"{field_path}.name", f"field '{field_name}' is declared twice")
            else:
                field_names.add(field_name)
            if str(spec_field.get("type", "")) not in SCALAR_TYPES:
                report.error(
                    "resource.field_unknown_type",
                    f"{field_path}.type",
                    f"type {spec_field.get('type')!r} is not a supported field type",
                )

    # --- explicit unknowns ------------------------------------------------
    unknowns = plan.get("unknowns")
    if not isinstance(unknowns, list) or not unknowns:
        report.error("unknown.missing", "$.unknowns", "the plan must record what it does not know")
    capabilities = plan.get("capabilities") or {}
    if capabilities.get("resource_count") != len(resources):
        report.error(
            "capabilities.resource_count",
            "$.capabilities.resource_count",
            f"declared {capabilities.get('resource_count')!r} but the plan has {len(resources)}",
        )
    if capabilities.get("page_count") != len(pages):
        report.error(
            "capabilities.page_count",
            "$.capabilities.page_count",
            f"declared {capabilities.get('page_count')!r} but the plan has {len(pages)} pages",
        )
    if bool(capabilities.get("requires_data_backend")) != bool(resources):
        report.error(
            "capabilities.backend",
            "$.capabilities.requires_data_backend",
            "requires_data_backend must match whether resources were declared",
        )
    shell = capabilities.get("current_shell_support") or {}
    if shell.get("supported") and not resources:
        report.error(
            "capabilities.shell",
            "$.capabilities.current_shell_support.supported",
            "the current shell cannot render a plan with no resources",
        )

    # --- against the specification ---------------------------------------
    if spec is not None:
        _check_against_spec(plan, spec, report, page_ids, page_routes, resource_names)

    return report


def _check_against_spec(plan, spec, report, page_ids, page_routes, resource_names):
    """A plan is a projection of the specification, never a superset of it."""
    spec_pages = {
        str(page.get("id")): page
        for page in spec.get("pages") or []
        if isinstance(page, dict) and page.get("id")
    }
    spec_routes = {str(page.get("route", "")): str(page.get("id", "")) for page in spec_pages.values()}
    for page_id in spec_pages:
        if page_id not in page_ids:
            report.error(
                "pages.missing_from_plan",
                "$.pages",
                f"the specification page '{page_id}' is not represented in the plan",
            )
    for page_id in page_ids:
        if page_id not in spec_pages:
            report.error(
                "pages.undeclared",
                "$.pages",
                f"page '{page_id}' is not in the specification, so it was invented",
            )
    for route, page_id in spec_routes.items():
        if route and page_routes.get(route) != page_id:
            report.error(
                "route.missing_from_plan",
                "$.routes",
                f"specification route '{route}' ({page_id}) is not represented with the same page id",
            )

    spec_entities = {
        snake(entity.get("name", "")): entity
        for entity in spec.get("entities") or []
        if isinstance(entity, dict)
    }
    for name in resource_names:
        entity = spec_entities.get(name)
        if entity is None:
            report.error(
                "resource.undeclared",
                "$.resources",
                f"resource '{name}' has no entity in the specification, so it was invented",
            )
            continue
        declared_fields = {
            snake(field.get("name", ""))
            for field in entity.get("fields") or []
            if isinstance(field, dict)
        }
        resource = next(item for item in plan.get("resources") or [] if item.get("name") == name)
        for position, spec_field in enumerate(resource.get("fields") or []):
            if spec_field.get("name") not in declared_fields:
                report.error(
                    "resource.field_undeclared",
                    f"$.resources[{plan.get('resources').index(resource)}].fields[{position}].name",
                    f"field '{spec_field.get('name')}' is not declared by specification entity '{name}'",
                )

    # Page facts must equal the specification's facts, not merely resemble them.
    spec_page_by_id = spec_pages
    for index, page in enumerate(plan.get("pages") or []):
        source_page = spec_page_by_id.get(str(page.get("id")))
        if not source_page:
            continue
        for key in ("title", "purpose", "layout"):
            planned = page.get(key) or {}
            original = source_page.get(key) or {}
            if "basis" in original and planned.get("basis") != original.get("basis"):
                report.error(
                    "provenance.basis_changed",
                    f"$.pages[{index}].{key}.basis",
                    f"the specification records basis {original.get('basis')!r}, the plan says {planned.get('basis')!r}",
                )
