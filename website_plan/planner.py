"""WebsitePlan -> the plan dict the existing PlannerAgent already understands.

This is the *distinct structured planning path* Phase 4 asks for. The
natural-language path (``core.project_contract.validate_plan``) infers a project
type from the sentence a user typed and then demands that every plural noun in
that sentence be covered by a planned resource. A URL is not a sentence: running a
website specification through that path either invents a resource from a route name
("docs" -> a `doc` table) or rejects a perfectly good plan for not mentioning a
noun. So URL-based planning stops here and never enters that function.

What this module produces is still the same plan *shape* -- ``project_name``,
``project_type``, ``resource``, ``resources``, ``scaffold``, task lists -- because
that is the contract ``PlannerAgent.create_blueprint`` consumes. It adds one
additive key, ``website``, which carries the page inventory the CRUD-shaped plan
cannot express. ``pipeline_readiness`` states, before anything is generated,
whether today's orchestrator can consume the result; it is not a promise that
Phase 5's page-router shell exists.
"""

from core.domain import plural_name
from website_plan.adapter import PlanBuildError
from website_plan.validator import validate_plan

PLANNER_VERSION = "1.0"

# Stated once, tested directly. Each invariant names the validator code that
# enforces it, so "we promise X" and "X is checked" cannot drift apart.
INVARIANTS = (
    (
        "INV-PAGES-PRESERVED",
        "every page of the specification appears exactly once, with the same page id and route",
        "pages.missing_from_plan",
    ),
    (
        "INV-NO-INVENTED-PAGES",
        "a plan may not contain a page the specification does not declare",
        "pages.undeclared",
    ),
    (
        "INV-ROUTES-UNIQUE",
        "every route is absolute, unique and names the page that declares it",
        "route.duplicate",
    ),
    (
        "INV-NAV-EXPLICIT",
        "every navigation destination is resolved to a declared route or listed as unresolved",
        "nav.unlisted_unresolved",
    ),
    (
        "INV-RESOURCES-DECLARED",
        "every database resource names a specification entity; nothing undeclared is introduced",
        "resource.undeclared",
    ),
    (
        "INV-PAGES-NOT-RESOURCES",
        "no resource may collide with a declared page route",
        "resource.page_collision",
    ),
    (
        "INV-TYPE-CONSISTENT",
        "project_type agrees with the resource inventory (frontend_only has none, full_stack has some)",
        "project.type_inconsistent",
    ),
    (
        "INV-PROVENANCE-KEPT",
        "observed and inferred values stay distinguishable and observed values keep their evidence",
        "provenance.observed_without_evidence",
    ),
    (
        "INV-UNKNOWN-STAYS-UNKNOWN",
        "an unexercised form submission is never reported as implemented behaviour",
        "unknown.promoted",
    ),
    (
        "INV-ASSET-PROVENANCE",
        "every asset reference names the page(s) it was observed on",
        "asset.missing_provenance",
    ),
)


def describe(plan):
    """A human sentence for the plan, not the URL it came from.

    ``description`` reaches prompts and fallbacks downstream, so it says what the
    plan *is*: how many pages, which routes, and whether a data model is included.
    """
    project = plan.get("project") or {}
    pages = plan.get("pages") or []
    resources = plan.get("resources") or []
    routes = ", ".join(page.get("route", "") for page in pages[:6])
    if len(pages) > 6:
        routes += f", and {len(pages) - 6} more"
    resource_note = (
        "with database resources: " + ", ".join(resource.get("name", "") for resource in resources)
        if resources
        else "no database resources: every declared page is static content"
    )
    return (
        f"Reconstruct {project.get('name', 'the website')} as a {project.get('project_type', 'website')} "
        f"application from a validated website specification. "
        f"{len(pages)} page(s): {routes}. "
        f"{resource_note}. "
        "Pages, routes, navigation, forms and design tokens come from the specification; "
        "behaviour that was not exercised during inspection stays unimplemented."
    )


def _tasks(plan):
    resources = plan.get("resources") or []
    pages = plan.get("pages") or []
    backend_tasks, frontend_tasks = [], []
    for resource in resources:
        name = resource.get("name", "")
        backend_tasks.append(f"Model the {name} resource and its API")
        frontend_tasks.append(f"Render the {name} surface")
    if pages and not resources:
        # Nothing to generate in this phase; the tasks describe intent so the plan
        # can be read, and pipeline_readiness refuses to hand it to the generator.
        frontend_tasks.append(f"Render {len(pages)} declared page route(s)")
    return backend_tasks, frontend_tasks


def to_generation_plan(plan):
    """Project a validated WebsitePlan into the PlannerAgent's plan dict."""
    if not isinstance(plan, dict):
        raise PlanBuildError("invalid_input", "the website plan must be a JSON object")
    report = validate_plan(plan)
    if not report.ok:
        first = report.errors[0]
        raise PlanBuildError(
            "invalid_plan",
            f"the website plan does not validate ({first.code} at {first.path}: {first.message})",
        )

    project = plan.get("project") or {}
    resources = plan.get("resources") or []
    pages = plan.get("pages") or []
    navigation = plan.get("navigation") or {}
    capabilities = plan.get("capabilities") or {}
    backend_tasks, frontend_tasks = _tasks(plan)

    website = {
        "planner_version": PLANNER_VERSION,
        "plan_version": plan.get("plan_version", ""),
        "plan_id": (plan.get("source") or {}).get("plan_id", ""),
        "reconstruction_id": (plan.get("source") or {}).get("reconstruction_id", ""),
        "source_url": (plan.get("source") or {}).get("url", ""),
        "project_type_basis": project.get("type_basis") or {},
        "pages": [
            {
                "id": page.get("id", ""),
                "route": page.get("route", ""),
                "url": page.get("url", ""),
                "title": (page.get("title") or {}).get("value", ""),
                "purpose": (page.get("purpose") or {}).get("value", ""),
                "purpose_basis": (page.get("purpose") or {}).get("basis", ""),
                "parent_id": page.get("parent_id", ""),
                "components": list(page.get("components") or []),
                "form_count": len(page.get("forms") or []),
                "section_roles": [(section.get("role") or {}).get("value", "") for section in page.get("sections") or []],
            }
            for page in pages
        ],
        "routes": [{"path": route.get("path", ""), "page_id": route.get("page_id", "")} for route in plan.get("routes") or []],
        "navigation": {
            "primary": [_nav_summary(item) for item in navigation.get("primary") or []],
            "footer": [_nav_summary(item) for item in navigation.get("footer") or []],
            "unresolved": [
                {"target": item.get("target", ""), "menu": item.get("menu", "")}
                for item in navigation.get("unresolved") or []
            ],
            "parents": dict(navigation.get("parents") or {}),
        },
        "resource_names": [resource.get("name", "") for resource in resources],
        "unknowns": [
            {"scope": unknown.get("scope", ""), "reason": unknown.get("reason", "")}
            for unknown in plan.get("unknowns") or []
        ],
        "capabilities": {
            "page_count": capabilities.get("page_count", len(pages)),
            "resource_count": capabilities.get("resource_count", len(resources)),
            "requires_page_router": bool(capabilities.get("requires_page_router")),
            "current_shell_support": dict(capabilities.get("current_shell_support") or {}),
        },
    }

    return {
        "project_name": project.get("name", "Reconstructed Website"),
        "description": describe(plan),
        # Declared explicitly, never inferred from the description: a URL is not a
        # request sentence and must not decide the project type.
        "project_type": project.get("project_type", "frontend_only"),
        "resource": resources[0].get("name", "") if resources else "",
        "resources": [dict(resource) for resource in resources],
        "domain_planned": bool(resources),
        "dropped_scope": [],
        "scaffold": "crud" if resources else "static",
        "backend_tasks": backend_tasks,
        "frontend_tasks": frontend_tasks,
        "website": website,
    }


def _nav_summary(item):
    return {
        "label": item.get("label", ""),
        "target": item.get("target", ""),
        "route": item.get("route", ""),
        "page_id": item.get("page_id", ""),
        "resolved": bool(item.get("resolved")),
    }


def pipeline_readiness(plan):
    """Whether today's orchestrator can consume this plan, and why not.

    Returning ``ready: False`` is the point: the alternative is handing the plan to
    ``contract_from_plan``, which requires at least one resource and would either
    raise or fall back to ``default_resources`` -- inventing a `item` table for a
    documentation site. Reporting the gap is the honest outcome for Phase 4.
    """
    resources = plan.get("resources") or []
    pages = plan.get("pages") or []
    shell = ((plan.get("capabilities") or {}).get("current_shell_support")) or {}
    reasons = []
    if not resources:
        reasons.append(
            "the domain contract requires at least one resource, and this plan correctly declares none"
        )
    if not shell.get("supported", bool(resources)):
        reasons.append(str(shell.get("reason", "the current shell cannot render this plan")))
    # One tab per resource: a page without a resource has no route in the shell, so
    # its declared route would silently disappear from the generated application.
    routes_lost = bool(resources) and len(pages) > len(resources)
    if routes_lost:
        reasons.append(
            f"{len(pages)} page route(s) cannot be rendered as {len(resources)} resource tab(s)"
        )
    return {
        "ready": bool(resources) and bool(shell.get("supported", True)) and not routes_lost,
        "reasons": reasons,
        "limitation": shell.get("limitation", ""),
        "required_in_phase5": [
            "a page-router frontend shell driven by declared routes instead of resources",
            "a domain contract that permits zero-resource, multi-page frontend-only projects",
        ],
    }


def assert_pipeline_ready(plan):
    """Raise rather than let the current pipeline invent a resource."""
    readiness = pipeline_readiness(plan)
    if not readiness["ready"]:
        raise PlanBuildError(
            "pipeline_incompatible",
            "; ".join(readiness["reasons"]) or "the current pipeline cannot consume this plan",
        )
    return plan
