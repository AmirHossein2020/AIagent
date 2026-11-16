"""Tests for Phase 5: a WebsitePlan generating a runnable, route-driven application.

Generation is deterministic, so most of what previously needed a browser is asserted on
the generated files: the route table, one component per declared page, the navigation
contract, the not-found route and the absence of an invented backend. The browser class
at the bottom drives the real build in Chromium and is opt-in through
``WEBSITE_BROWSER_TEST=1`` because it needs Node and a Chromium-based browser.

Two kinds of regression are pinned here as well:

* the natural-language generation path is unchanged — ``contract_from_plan`` still
  invents the default resource for a prose plan without a domain, and a prose plan
  still produces exactly the resources, scaffold and backend files it did before;
* a resource-free *website* contract is only reachable through the explicit
  ``scaffold == "static"`` opt-in, so a prose plan can never accidentally lose its
  resource.
"""

import json
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from agents.planner import PlannerAgent
from core.domain import DomainContract, contract_from_plan
from website_plan import adapt
from website_plan.frontend import (
    app_source,
    component_name,
    frontend_files,
    page_file,
    route_map,
    site_payload,
)
from website_plan.generate import GenerationError, check_project, generate_project
from website_plan_tests import fixtures as wfx

BROWSER_TESTS = os.environ.get("WEBSITE_BROWSER_TEST") == "1"


def docs_plan():
    return adapt(wfx.docs_spec())


def marketing_plan():
    return adapt(wfx.marketing_spec())


def dashboard_plan():
    return adapt(wfx.dashboard_spec())


def generation_plan(plan):
    """The dict the contract and the generator consume, built the Phase 4 way."""
    from website_plan import to_generation_plan

    return to_generation_plan(plan)


class GenerationTestCase(unittest.TestCase):
    """Generates into a temporary directory so the suite never writes to output/."""

    plan = None

    @classmethod
    def setUpClass(cls):
        cls._directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls._directory.cleanup)
        cls.project = generate_project(cls.plan(), output_root=cls._directory.name)

    def source(self, relative):
        path = self.project.frontend / relative
        self.assertTrue(path.exists(), f"{relative} was not generated")
        return path.read_text(encoding="utf-8")


class RouteRenderingTests(GenerationTestCase):
    """Every declared route is a rendered page, not a tab or a CRUD screen."""

    plan = staticmethod(docs_plan)

    def test_one_component_per_declared_page(self):
        plan = self.plan()
        for page in plan["pages"]:
            self.assertTrue((self.project.frontend / page_file(page["id"]).removeprefix("frontend/")).exists(), page["id"])
        self.assertEqual(set(self.project.page_components), {page["id"] for page in plan["pages"]})

    def test_app_registry_renders_every_page_by_id(self):
        source = self.source("src/App.jsx")
        for page in self.plan()["pages"]:
            self.assertIn(f'"{page["id"]}": {component_name(page["id"])}', source)
        self.assertEqual(source.count("from \"./pages/"), len(self.plan()["pages"]) + 1)  # + NotFoundPage

    def test_route_table_is_the_plans_route_table(self):
        self.assertEqual(self.project.routes, route_map(self.plan()))
        payload = site_payload(self.plan())
        self.assertEqual({page["route"]: page["id"] for page in payload["pages"]}, route_map(self.plan()))

    def test_site_data_records_page_ids_routes_and_titles(self):
        payload = site_payload(self.plan())
        for page in self.plan()["pages"]:
            entry = next(item for item in payload["pages"] if item["id"] == page["id"])
            self.assertEqual(entry["route"], page["route"])
            self.assertEqual(entry["title"], page["title"]["value"])
            self.assertEqual(entry["purposeBasis"], page["purpose"]["basis"])

    def test_page_sections_come_from_the_plan(self):
        payload = site_payload(self.plan())
        for page in self.plan()["pages"]:
            entry = next(item for item in payload["pages"] if item["id"] == page["id"])
            self.assertEqual(len(entry["sections"]), len(page["sections"]))
            self.assertEqual(
                [section["heading"] for section in entry["sections"]],
                [section["heading"].split(": ", 1)[-1] if section["heading"] else "" for section in page["sections"]],
            )


class NavigationTests(GenerationTestCase):
    """Internal navigation links to declared routes and never invents a destination."""

    plan = staticmethod(marketing_plan)

    def test_resolved_items_link_to_declared_routes(self):
        plan = self.plan()
        payload = site_payload(plan)
        internal = [item for item in payload["primaryNav"] if item["kind"] == "internal"]
        resolved_routes = {
            item["route"] for item in (plan.get("navigation") or {}).get("primary") or [] if item.get("resolved")
        }
        self.assertTrue(internal)
        self.assertEqual({item["route"] for item in internal}, resolved_routes)
        for item in internal:
            self.assertIn(item["route"], route_map(plan))
            self.assertEqual(item["pageId"], route_map(plan)[item["route"]])

    def test_nav_component_links_with_the_router_helper(self):
        source = self.source("src/components/SiteNav.jsx")
        self.assertIn("href={href(item.route)}", source)
        self.assertIn('data-route={item.route}', source)
        self.assertIn("aria-current", source)

    def test_navigation_state_marks_the_current_page(self):
        source = self.source("src/components/SiteNav.jsx")
        self.assertIn('item.route === route', source)

    def test_header_links_back_home(self):
        source = self.source("src/components/SiteHeader.jsx")
        self.assertIn("href={href(SITE.homeRoute)}", source)


class SharedLayoutTests(GenerationTestCase):
    """Header, primary navigation and footer are one shared layout, used by every page."""

    plan = staticmethod(docs_plan)

    def test_app_renders_the_shared_header_and_footer(self):
        source = self.source("src/App.jsx")
        self.assertIn("<SiteHeader route={route} />", source)
        self.assertIn("<SiteFooter />", source)
        self.assertIn('className="app-main"', source)

    def test_every_page_uses_the_shared_layout(self):
        for page in self.plan()["pages"]:
            source = self.source(page_file(page["id"]).removeprefix("frontend/"))
            self.assertIn('import PageLayout from "../components/PageLayout.jsx"', source)
            self.assertIn("<PageLayout", source)

    def test_footer_holds_footer_navigation_and_provenance(self):
        source = self.source("src/components/SiteFooter.jsx")
        self.assertIn("SITE.footerNav", source)
        self.assertIn("SITE.sourceUrl", source)

    def test_sections_render_role_heading_and_measurement(self):
        source = self.source("src/components/SectionBlock.jsx")
        self.assertIn("data-section-role", source)
        self.assertIn("data-section-basis", source)
        self.assertIn("section.textLength", source)


class FrontendOnlyZeroResourceTests(GenerationTestCase):
    """A website with no data surface gets a project with no backend at all."""

    plan = staticmethod(docs_plan)

    def test_contract_accepts_zero_resources_for_a_static_frontend(self):
        generation = generation_plan(self.plan())
        self.assertEqual(generation["scaffold"], "static")
        contract = contract_from_plan(generation)
        self.assertIsInstance(contract, DomainContract)
        self.assertEqual(contract.resources, [])
        self.assertEqual(contract.resource, "")
        self.assertTrue(contract.frontend)
        self.assertFalse(contract.backend)

    def test_no_api_client_or_crud_screen_is_generated(self):
        files = self.project.files
        self.assertNotIn("frontend/src/api.js", files)
        crud_screens = [
            name
            for name in files
            if name.endswith(("Form.jsx", "List.jsx", "Item.jsx")) and not name.endswith("ObservedForm.jsx")
        ]
        self.assertEqual(crud_screens, [])
        for relative in ("src/App.jsx", "src/site.js", "src/components/ObservedForm.jsx"):
            self.assertNotIn("fetch(", self.source(relative))

    def test_no_backend_directory_is_created(self):
        self.assertFalse((self.project.root / "backend").exists())

    def test_project_carries_its_plan_as_provenance(self):
        copied = json.loads((self.project.root / "website_plan.json").read_text(encoding="utf-8"))
        self.assertEqual(copied["source"]["plan_id"], self.plan()["source"]["plan_id"])
        readme = (self.project.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(self.plan()["source"]["url"], readme)
        self.assertIn("What this application does not do", readme)


class DeclaredResourceTests(GenerationTestCase):
    """A plan with real resources keeps them as data, without inventing screens."""

    plan = staticmethod(dashboard_plan)

    def test_resources_are_preserved_in_the_contract_and_the_site_data(self):
        generation = generation_plan(self.plan())
        contract = contract_from_plan(generation)
        self.assertEqual(contract.names(), ["customer", "order"])
        payload = site_payload(self.plan())
        self.assertEqual([resource["name"] for resource in payload["resources"]], ["customer", "order"])
        self.assertEqual(payload["resourceCount"], 2)

    def test_pages_are_still_rendered_as_pages(self):
        routes = route_map(self.plan())
        self.assertEqual(routes, {"/customers/": "page-customers", "/orders/": "page-orders"})
        for page_id in routes.values():
            self.assertTrue((self.project.frontend / page_file(page_id).removeprefix("frontend/")).exists())

    def test_no_crud_screen_is_invented_for_the_resources(self):
        files = self.project.files
        self.assertFalse(any("OrderForm.jsx" in name or "CustomerList.jsx" in name for name in files))
        self.assertNotIn("fetch(", self.source("src/App.jsx"))


class UnknownAndUnresolvedRouteTests(GenerationTestCase):
    """Unknown routes and uninspected destinations are handled, not invented."""

    plan = staticmethod(marketing_plan)

    def test_not_found_page_exists_and_is_rendered_for_unknown_routes(self):
        app = self.source("src/App.jsx")
        self.assertIn('import NotFoundPage from "./pages/NotFoundPage.jsx"', app)
        self.assertIn("NotFoundPage", app)
        not_found = self.source("src/pages/NotFoundPage.jsx")
        self.assertIn("Page not found", not_found)
        self.assertIn("SITE.pages.map((page) => page.route)", not_found)

    def test_unresolved_destinations_are_not_links(self):
        plan = adapt(wfx.unresolved_link_spec())
        nav = self.source("src/components/SiteNav.jsx")
        self.assertIn('item.kind === "unresolved"', nav)
        self.assertIn("data-unresolved={item.target}", nav)
        self.assertIn('aria-disabled="true"', nav)
        # The unresolved branch renders a span; only the internal branch may render a link.
        unresolved_branch = nav.split('item.kind === "unresolved"')[1].split("if (item.kind === \"external\")")[0]
        self.assertIn("<span", unresolved_branch)
        self.assertNotIn("<a", unresolved_branch)
        self.assertTrue(site_payload(plan)["unresolved"])

    def test_external_destinations_keep_their_observed_url(self):
        from website_plan.frontend import nav_items

        items = nav_items(self.plan(), "footer")
        external = [item for item in items if item["kind"] == "external"]
        self.assertTrue(external)
        for item in external:
            self.assertTrue(item["target"].startswith("http"))
        nav = self.source("src/components/SiteNav.jsx")
        self.assertIn('href={item.target}', nav)
        self.assertIn('rel="noopener noreferrer"', nav)


class FidelityProtectionTests(GenerationTestCase):
    """The generated app cannot silently become a shell around the source site."""

    plan = staticmethod(docs_plan)

    def test_no_source_runtime_dependency(self):
        for relative in ("index.html", "src/site.js", "src/components/ObservedAsset.jsx"):
            source = self.source(relative).lower()
            self.assertNotIn("<iframe", source)
            self.assertNotIn("<img", source)

    def test_images_are_alt_text_placeholders_with_recorded_provenance(self):
        source = self.source("src/components/ObservedAsset.jsx")
        self.assertIn("data-asset-src={image.url}", source)
        self.assertIn("asset__placeholder", source)

    def test_forms_render_observed_controls_and_admit_unknown_submission(self):
        plan = marketing_plan()
        project = generate_project(plan, output_root=self._directory.name + "/forms")
        form = (project.frontend / "src" / "components" / "ObservedForm.jsx").read_text(encoding="utf-8")
        self.assertIn("event.preventDefault()", form)
        self.assertIn("Submission behaviour was not observed", form)
        payload = site_payload(plan)
        contact = next(page for page in payload["pages"] if page["id"] == "page-contact")
        self.assertEqual([control["name"] for control in contact["forms"][0]["controls"]], ["name", "email", "message"])

    def test_design_tokens_become_readable_css_variables(self):
        css = self.source("src/App.css")
        self.assertIn("--color-text:", css)
        self.assertIn("--color-surface:", css)
        self.assertIn("--font-body:", css)
        # A measured colour that would be illegible on the surface is replaced.
        from website_plan.frontend import contrast_ratio, parse_colour

        values = dict(re.findall(r"--color-(text|surface|muted):\s*([^;]+);", css))
        text = parse_colour(values["text"])
        surface = parse_colour(values["surface"])
        muted = parse_colour(values["muted"])
        self.assertGreaterEqual(contrast_ratio(text, surface), 4.5)
        self.assertGreaterEqual(contrast_ratio(muted, surface), 3.0)

    def test_illegible_observed_text_colour_is_replaced(self):
        plan = marketing_plan()
        plan["design"]["tokens"]["palette_roles"]["text_primary"] = {"value": "#ffffff", "basis": "observed"}
        plan["design"]["tokens"]["palette_roles"]["surface"] = {"value": "#ffffff", "basis": "observed"}
        files = frontend_files(plan)
        css = files["frontend/src/App.css"]
        self.assertIn("--color-text: #000000;", css)


class DeterminismTests(unittest.TestCase):
    """The same plan must always produce the same application."""

    def test_two_generations_are_identical(self):
        plan = docs_plan()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            one = generate_project(plan, output_root=first)
            two = generate_project(plan, output_root=second)
            self.assertEqual(one.files, two.files)
            for relative in one.files:
                left = (one.root / relative).read_text(encoding="utf-8")
                right = (two.root / relative).read_text(encoding="utf-8")
                self.assertEqual(left, right, relative)

    def test_project_directory_name_is_filesystem_safe(self):
        plan = docs_plan()
        plan["project"]["name"] = 'Docs: "Reference" <2026>'
        with tempfile.TemporaryDirectory() as directory:
            project = generate_project(plan, output_root=directory)
            name = project.root.name
            self.assertNotIn(":", name)
            self.assertNotIn('"', name)
            self.assertNotIn("<", name)

    def test_an_invalid_plan_is_refused(self):
        plan = docs_plan()
        plan["pages"] = []
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(GenerationError):
                generate_project(plan, output_root=directory)


class SelfCheckTests(GenerationTestCase):
    """``check_project`` has to fail on the corruption it exists to catch."""

    plan = staticmethod(docs_plan)

    def _corrupted_copy(self):
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, True)
        project = generate_project(self.plan(), output_root=directory)
        return project

    def test_clean_project_has_no_problem(self):
        self.assertEqual(check_project(self.project), [])

    def test_missing_page_component_is_reported(self):
        project = self._corrupted_copy()
        page = self.plan()["pages"][0]
        (project.frontend / page_file(page["id"]).removeprefix("frontend/")).unlink()
        problems = check_project(project)
        self.assertTrue(any(page["id"] in problem or component_name(page["id"]) in problem for problem in problems), problems)

    def test_injected_api_client_is_reported(self):
        project = self._corrupted_copy()
        app = project.frontend / "src" / "App.jsx"
        app.write_text(app.read_text(encoding="utf-8") + "\nfetch('/api/items/');\n", encoding="utf-8")
        problems = check_project(project)
        self.assertTrue(any("API client" in problem for problem in problems), problems)

    def test_injected_iframe_is_reported(self):
        project = self._corrupted_copy()
        app = project.frontend / "src" / "App.jsx"
        app.write_text(
            app.read_text(encoding="utf-8").replace("</main>", '<iframe src="https://docs.example.test/" /></main>'),
            encoding="utf-8",
        )
        problems = check_project(project)
        self.assertTrue(any("iframe" in problem for problem in problems), problems)

    def test_invented_route_is_reported(self):
        project = self._corrupted_copy()
        route = self.plan()["pages"][0]["route"]
        site = project.frontend / "src" / "site.js"
        site.write_text(
            site.read_text(encoding="utf-8").replace(f'"route": {json.dumps(route)}', '"route": "/careers/"', 1),
            encoding="utf-8",
        )
        problems = check_project(project)
        self.assertTrue(any(route in problem for problem in problems), problems)


class NaturalLanguageRegressionTests(unittest.TestCase):
    """Prose planning keeps its resources, its scaffold and its backend files."""

    def _prose_plan(self, resources, project_type, scaffold, description):
        # The prose planner always names a resource (`infer_resource`), even when it
        # returns no resource contract: that is what the default fallback uses.
        return {
            "project_name": "Simple Todo App",
            "description": description,
            "project_type": project_type,
            "resource": resources[0]["name"] if resources else "todo",
            "resources": resources,
            "scaffold": scaffold,
            "domain_planned": bool(resources),
            "backend_tasks": ["Model the todo resource and its API"],
            "frontend_tasks": ["Render the todo surface"],
        }

    def test_prose_plan_without_resources_still_gets_the_default_resource(self):
        plan = self._prose_plan([], "full_stack", "crud", "Build a simple todo app with a React frontend and a Django API")
        contract = contract_from_plan(plan)
        self.assertEqual(contract.names(), ["todo"])
        self.assertEqual([field.name for field in contract.resources[0].fields], ["title", "description", "completed"])

    def test_a_minimal_prose_frontend_keeps_its_default_resource(self):
        plan = self._prose_plan([], "frontend_only", "minimal", "Create a landing page with a React frontend")
        plan["resource"] = "item"
        contract = contract_from_plan(plan)
        self.assertEqual(len(contract.resources), 1)
        self.assertEqual(contract.resource, "item")

    def test_static_scaffold_is_the_only_zero_resource_path(self):
        plan = self._prose_plan([], "full_stack", "static", "Build a simple todo app")
        # Even with the opt-in flag, a plan that asks for a backend keeps its resource.
        self.assertEqual(contract_from_plan(plan).names(), ["todo"])

    def test_declared_resources_are_untouched(self):
        resources = [{"name": "book", "fields": [{"name": "title", "type": "str"}]}]
        plan = self._prose_plan(resources, "api_only", "minimal", "Build a REST API for books with Django")
        contract = contract_from_plan(plan)
        self.assertEqual(contract.names(), ["book"])
        self.assertEqual(contract.project_type, "api_only")

    def test_blueprint_for_a_prose_plan_is_unchanged(self):
        plan = self._prose_plan(
            [{"name": "todo", "fields": [{"name": "title", "type": "str", "required": True}, {"name": "completed", "type": "bool"}]}],
            "full_stack",
            "crud",
            "Build a simple todo app with a React frontend and a Django API",
        )
        blueprint, tasks = PlannerAgent().create_blueprint(plan)
        self.assertTrue(any(path.startswith("backend/apps/todo/") for path in blueprint.backend_files))
        self.assertIn("frontend/src/api.js", blueprint.frontend_files)
        self.assertIn("frontend/src/pages/TodoPage.jsx", blueprint.frontend_files)
        self.assertTrue(tasks)


class PlaceholderTests(unittest.TestCase):
    """Guards the fixture/plan seam the rest of this module relies on."""

    def test_component_names_are_valid_and_unique(self):
        plan = docs_plan()
        names = [component_name(page["id"]) for page in plan["pages"]]
        self.assertEqual(len(names), len(set(names)))
        for name in names:
            self.assertRegex(name, r"^Page[A-Za-z0-9]*$")
            self.assertTrue(name[0].isupper())

    def test_generated_files_are_a_closed_set(self):
        files = frontend_files(docs_plan())
        self.assertIn("frontend/src/App.jsx", files)
        self.assertIn("frontend/src/App.css", files)
        self.assertIn("frontend/src/site.js", files)
        self.assertIn("frontend/src/pages/NotFoundPage.jsx", files)
        self.assertEqual(len(files), 14 + len(docs_plan()["pages"]))


@unittest.skipUnless(BROWSER_TESTS, "set WEBSITE_BROWSER_TEST=1 to build and drive the generated app")
class BrowserVerificationTests(unittest.TestCase):
    """The end-to-end proof: install, build, serve the bundle, drive it in Chromium."""

    def test_reconstruction_renders_every_route_and_navigates(self):
        from website_plan.generate import build_frontend, install_dependencies
        from website_plan.verify import verify_project

        plan = docs_plan()
        with tempfile.TemporaryDirectory() as directory:
            project = generate_project(plan, output_root=directory)
            self.assertTrue(install_dependencies(project).ok)
            self.assertTrue(build_frontend(project).ok)
            report = verify_project(project, screenshots_dir=Path(directory) / "shots")
            self.assertTrue(report.ok, [check.to_dict() for check in report.failures])
            routes = {page["route"]: page["page_id"] for page in report.pages}
            self.assertEqual(routes, route_map(plan))
            self.assertEqual(len(report.pages), len(plan["pages"]))


if __name__ == "__main__":
    unittest.main()
