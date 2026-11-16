"""Tests for WebsitePlan: WebsiteSpec -> structured planning input (Phase 4).

Three things are under test, and they are tested separately on purpose:

* the **adapter** turns a validated specification into a page inventory, and a page
  never becomes a database resource just because it exists;
* the **validator** can prove a plan is a faithful projection of its specification,
  so a corrupted plan fails loudly instead of generating the wrong application;
* the **structured planner** hands that plan to the existing planner contract without
  routing URL input through lexical noun matching, and the natural-language path is
  unchanged.

Every mutation test corrupts exactly one property of a valid plan and asserts the
specific error code, because a validator that says "invalid" without naming the
broken invariant cannot be acted on.
"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core import project_contract
from core.domain import contract_from_plan, plural_name, snake
from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED, BASIS_UNKNOWN
from site_spec import build_spec
from site_spec_tests import fixtures as fx
from website_plan import (
    INVARIANTS,
    PLAN_VERSION,
    PlanBuildError,
    adapt,
    assert_pipeline_ready,
    describe,
    pipeline_readiness,
    project_name,
    to_generation_plan,
    to_markdown,
    validate_plan,
)
from website_plan_tests import fixtures as wfx

ROOT = Path(__file__).resolve().parent


def codes(report):
    return sorted({issue.code for issue in report.issues})


def paths_for(report, code):
    return sorted(issue.path for issue in report.issues if issue.code == code)


def corrupted(plan):
    return copy.deepcopy(plan)


def page_by_id(plan, page_id):
    for page in plan["pages"]:
        if page["id"] == page_id:
            return page
    raise AssertionError(f"page {page_id} is not in the plan")


def asset_spec():
    """A page with images, so asset provenance has something to protect."""
    return build_spec(
        fx.inspection(
            [
                fx.page(
                    "https://a.test/",
                    title="Asset Site",
                    sections=[fx.section("main", heading="h1: Assets")],
                    canonical="/",
                    page_assets=fx.assets(
                        images=[fx.image("/static/logo.svg", alt="Logo"), fx.image("/static/hero.png")]
                    ),
                )
            ],
            origin="https://a.test",
            requested_url="https://a.test/",
            entry_url="https://a.test/",
        )
    )


def unresolved_link_spec():
    """Header navigation points at pages the crawler never inspected."""
    links = [
        ("Home", "https://a.test/"),
        ("Private", "https://a.test/private/"),
        ("Deleted", "https://a.test/gone/"),
        ("Elsewhere", "https://other.test/"),
    ]
    regions = [fx.nav_region("header nav", [fx.link(label, href) for label, href in links])]
    return build_spec(
        fx.inspection(
            [
                fx.page(
                    "https://a.test/",
                    title="Link Site",
                    sections=[fx.section("main", heading="h1: Links")],
                    nav_regions=regions,
                    canonical="/",
                )
            ],
            origin="https://a.test",
            requested_url="https://a.test/",
            entry_url="https://a.test/",
            skipped=[{"url": "https://a.test/private/", "reason": "robots", "detail": "Disallow: /private/"}],
        )
    )


class AdapterContractTests(unittest.TestCase):
    """The plan is a documented object, not whatever the adapter happened to emit."""

    def test_plan_carries_every_required_key(self):
        plan = adapt(wfx.docs_spec())
        for key in (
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
        ):
            self.assertIn(key, plan)
        self.assertEqual(plan["plan_version"], PLAN_VERSION)
        self.assertTrue(plan["source"]["plan_id"].startswith("wplan-"))

    def test_adaptation_is_deterministic(self):
        spec = wfx.marketing_spec()
        first = json.dumps(adapt(spec), sort_keys=True)
        second = json.dumps(copy.deepcopy(spec), sort_keys=True)
        # The second run re-derives from a round-tripped spec: the plan may not
        # depend on dict insertion order or mutable state carried between calls.
        third = json.dumps(adapt(json.loads(second)), sort_keys=True)
        self.assertEqual(first, third)
        self.assertEqual(first, json.dumps(adapt(spec), sort_keys=True))

    def test_project_identity_comes_from_the_specification(self):
        spec = wfx.docs_spec()
        plan = adapt(spec)
        self.assertEqual(plan["project"]["name"], "Example Docs")
        self.assertEqual(plan["project"]["title"]["value"], spec["identity"]["title"]["value"])
        self.assertEqual(plan["project"]["title"]["basis"], BASIS_OBSERVED)
        self.assertEqual(plan["project"]["language"]["value"], "en")

    def test_project_name_is_contract_safe(self):
        for spec in (wfx.docs_spec(), wfx.missing_metadata_spec()):
            name = project_name(spec)
            self.assertRegex(name, r"^[A-Za-z0-9][A-Za-z0-9 _-]*$", name)
            self.assertLessEqual(len(name), 60)
            self.assertNotIn(".", name)

    def test_missing_title_falls_back_to_the_host_and_says_so(self):
        plan = adapt(wfx.missing_metadata_spec())
        self.assertEqual(plan["project"]["title"]["basis"], BASIS_UNKNOWN)
        self.assertIn("docs", plan["project"]["name"])
        self.assertTrue(validate_plan(plan, wfx.missing_metadata_spec()).ok)

    def test_non_object_input_is_rejected(self):
        with self.assertRaises(PlanBuildError) as raised:
            adapt(["not", "a", "spec"])
        self.assertEqual(raised.exception.reason, "invalid_input")

    def test_invalid_specification_is_never_adapted(self):
        broken = copy.deepcopy(wfx.docs_spec())
        broken["pages"][0]["route"] = "not-a-route"
        with self.assertRaises(PlanBuildError) as raised:
            adapt(broken)
        self.assertEqual(raised.exception.reason, "invalid_spec")

    def test_pageless_specification_is_rejected(self):
        pageless = copy.deepcopy(wfx.docs_spec())
        pageless["pages"] = []
        with self.assertRaises(PlanBuildError):
            adapt(pageless)

    def test_assets_keep_the_page_they_were_seen_on(self):
        plan = adapt(asset_spec())
        images = plan["assets"]["images"]
        self.assertEqual([image["url"] for image in images], ["/static/hero.png", "/static/logo.svg"])
        for image in images:
            self.assertEqual(image["source_pages"], ["page-root"])
            self.assertTrue(image["evidence"])
        logo = next(image for image in images if image["url"] == "/static/logo.svg")
        self.assertEqual(logo["alt"], "Logo")
        self.assertTrue(validate_plan(plan, asset_spec()).ok)

    def test_design_tokens_are_carried_when_the_spec_has_them(self):
        spec = asset_spec()
        plan = adapt(spec)
        self.assertIn("design", plan)
        self.assertIn("tokens", plan["design"])
        self.assertEqual(set(plan["design"]["tokens"]), set(spec["design"]) & set(plan["design"]["tokens"]))
        self.assertTrue(plan["design"]["tokens"])


class DocumentationSiteTests(unittest.TestCase):
    """Four pages, no data surfaces: a documentation site, not a CRUD app."""

    def setUp(self):
        self.spec = wfx.docs_spec()
        self.plan = adapt(self.spec)
        self.report = validate_plan(self.plan, self.spec)

    def test_plan_is_valid(self):
        self.assertTrue(self.report.ok, self.report.issues)

    def test_every_declared_page_survives_with_its_id_and_route(self):
        spec_pages = {page["id"]: page["route"] for page in self.spec["pages"]}
        plan_pages = {page["id"]: page["route"] for page in self.plan["pages"]}
        self.assertEqual(plan_pages, spec_pages)
        self.assertEqual(len(self.plan["routes"]), len(spec_pages))
        self.assertEqual({route["path"] for route in self.plan["routes"]}, set(spec_pages.values()))

    def test_no_page_becomes_a_resource(self):
        self.assertEqual(self.plan["resources"], [])
        self.assertEqual(self.plan["resource_evidence"], {})
        self.assertEqual(self.spec["entities"], [])

    def test_project_type_is_frontend_only_with_a_basis(self):
        project = self.plan["project"]
        self.assertEqual(project["project_type"], "frontend_only")
        self.assertEqual(project["type_basis"]["basis"], BASIS_INFERRED)
        self.assertGreaterEqual(project["type_basis"]["confidence"], 0.0)

    def test_navigation_resolves_to_declared_pages(self):
        # Phase 3 already normalises a same-origin link to its route, so a plan
        # item's target is that route and its page id is the page's identity.
        primary = {item["target"]: item for item in self.plan["navigation"]["primary"]}
        self.assertEqual(primary["/"]["page_id"], "page-root")
        self.assertEqual(primary["/guides/"]["page_id"], "page-guides")
        self.assertEqual(primary["/api/"]["page_id"], "page-api")
        self.assertTrue(primary["/guides/"]["resolved"])
        self.assertTrue(all(item["resolved"] for item in primary.values()))
        external = {item["target"] for item in self.plan["navigation"]["external"]}
        self.assertEqual(external, {"https://github.com/example/docs"})

    def test_multi_page_plans_ask_for_a_page_router(self):
        capabilities = self.plan["capabilities"]
        self.assertTrue(capabilities["multi_page"])
        self.assertTrue(capabilities["requires_page_router"])
        self.assertFalse(capabilities["requires_data_backend"])
        self.assertFalse(capabilities["current_shell_support"]["supported"])

    def test_sections_and_components_are_described_not_generated(self):
        home = page_by_id(self.plan, "page-root")
        self.assertEqual(len(home["sections"]), 1)
        self.assertEqual(home["sections"][0]["heading"], "h1: Example Docs")
        self.assertEqual(home["sections"][0]["role"]["value"], "hero")
        self.assertEqual(home["sections"][0]["role"]["basis"], BASIS_INFERRED)
        # The shared navigation is a component, so the page lists component ids
        # and the components list says which pages each one appears on.
        component_ids = {component["id"] for component in self.plan["components"]}
        self.assertTrue(set(home["components"]) <= component_ids)
        self.assertEqual(sorted(component_ids), ["nav-footer-2", "nav-primary-1"])
        for component in self.plan["components"]:
            self.assertIn("page-root", component["page_ids"])
            self.assertEqual(component["grouping"]["basis"], BASIS_OBSERVED)

    def test_unknowns_are_recorded(self):
        # An uninspected page (robots) and unexercised behaviour are both unknowns.
        self.assertTrue(any(unknown["reason"] == "robots" for unknown in self.plan["unknowns"]))
        self.assertTrue(any(unknown["scope"] == "interaction" for unknown in self.plan["unknowns"]))
        self.assertTrue(all(unknown["impact"] for unknown in self.plan["unknowns"]))
        self.assertEqual(len(self.plan["unobserved_behaviour"]), 5)


class MarketingSiteTests(unittest.TestCase):
    """Landing, about and contact: three pages, one form, still no backend."""

    def setUp(self):
        self.spec = wfx.marketing_spec()
        self.plan = adapt(self.spec)

    def test_pages_and_routes(self):
        self.assertEqual(
            [(page["id"], page["route"]) for page in self.plan["pages"]],
            [("page-about", "/about/"), ("page-contact", "/contact/"), ("page-root", "/")],
        )
        self.assertTrue(validate_plan(self.plan, self.spec).ok)

    def test_a_contact_form_does_not_create_a_resource(self):
        self.assertEqual(self.plan["resources"], [])
        self.assertEqual(self.plan["project"]["project_type"], "frontend_only")
        contact = page_by_id(self.plan, "page-contact")
        self.assertEqual(len(contact["forms"]), 1)

    def test_form_controls_are_preserved(self):
        form = page_by_id(self.plan, "page-contact")["forms"][0]
        self.assertEqual(form["method"], "POST")
        self.assertEqual(form["action"], "https://marketing.example.test/contact/")
        self.assertEqual([control["name"] for control in form["controls"]], ["name", "email", "message"])
        self.assertEqual(form["required_count"], 2)
        self.assertTrue(all(control["required"] for control in form["controls"][:2]))


class ContentSiteTests(unittest.TestCase):
    """Two article pages that look identical are still two distinct pages."""

    def setUp(self):
        self.spec = wfx.content_spec()
        self.plan = adapt(self.spec)

    def test_identical_looking_articles_stay_distinct(self):
        routes = {page["id"]: page["route"] for page in self.plan["pages"]}
        self.assertEqual(routes["page-article-one"], "/article-one/")
        self.assertEqual(routes["page-article-two"], "/article-two/")
        titles = {page["title"]["value"] for page in self.plan["pages"] if page["id"] != "page-root"}
        self.assertEqual(titles, {"An article | Journal"})
        self.assertTrue(validate_plan(self.plan, self.spec).ok)

    def test_content_site_declares_no_resources(self):
        self.assertEqual(self.plan["resources"], [])


class DashboardTests(unittest.TestCase):
    """A dashboard with write affordances is the one case that earns a backend."""

    def setUp(self):
        self.spec = wfx.dashboard_spec()
        self.plan = adapt(self.spec)
        self.report = validate_plan(self.plan, self.spec)

    def test_plan_is_valid(self):
        self.assertTrue(self.report.ok, self.report.issues)

    def test_resources_come_from_declared_entities_only(self):
        declared = {snake(entity["name"]) for entity in self.spec["entities"]}
        planned = [resource["name"] for resource in self.plan["resources"]]
        self.assertEqual(planned, ["customer", "order"])
        self.assertTrue(set(planned) <= declared)

    def test_resources_are_full_stack(self):
        self.assertEqual(self.plan["project"]["project_type"], "full_stack")
        self.assertTrue(self.plan["capabilities"]["requires_data_backend"])

    def test_pages_are_still_pages(self):
        page_ids = {page["id"] for page in self.plan["pages"]}
        self.assertEqual(page_ids, {"page-orders", "page-customers"})
        # No resource may take a page's name or route.
        for resource in self.plan["resources"]:
            self.assertNotIn(resource["name"], page_ids)
            self.assertNotIn(f"/{resource['name']}/", {page["route"] for page in self.plan["pages"]})

    def test_fields_are_a_subset_of_the_declared_entity(self):
        order = next(resource for resource in self.plan["resources"] if resource["name"] == "order")
        self.assertEqual([field["name"] for field in order["fields"]], ["reference", "total"])
        self.assertTrue(all(field["type"] in ("str", "decimal") for field in order["fields"]))
        self.assertEqual(order["api_path"], plural_name("order"))

    def test_resource_evidence_is_kept(self):
        evidence = self.plan["resource_evidence"]["order"]
        self.assertEqual(evidence["basis"], BASIS_INFERRED)
        self.assertIn("new order form", evidence["evidence_surfaces"])
        self.assertTrue(evidence["crud"]["create"])
        self.assertEqual(evidence["source_pages"], ["page-orders"])


class FormWithoutBackendTests(unittest.TestCase):
    """A form proves a control exists, never that a server stores anything."""

    def test_form_submission_stays_unknown(self):
        plan = adapt(wfx.marketing_spec())
        form = page_by_id(plan, "page-contact")["forms"][0]
        self.assertEqual(form["submission"]["value"], "unobserved")
        self.assertEqual(form["submission"]["basis"], BASIS_UNKNOWN)

    def test_promoted_submission_behaviour_is_rejected(self):
        plan = corrupted(adapt(wfx.marketing_spec()))
        form = page_by_id(plan, "page-contact")["forms"][0]
        form["submission"] = {
            "value": "implemented",
            "basis": BASIS_OBSERVED,
            "evidence": [{"kind": "selector", "ref": "main form", "page": "https://marketing.example.test/contact/"}],
        }
        report = validate_plan(plan)
        self.assertFalse(report.ok)
        self.assertIn("unknown.promoted", codes(report))

    def test_a_write_form_without_an_entity_is_still_not_a_resource(self):
        plan = adapt(wfx.unsupported_field_spec())
        self.assertEqual(plan["project"]["project_type"], "full_stack")
        booking = next(resource for resource in plan["resources"] if resource["name"] == "booking")
        # 'timerange' is not a supported column type: it is dropped and described.
        self.assertEqual([field["name"] for field in booking["fields"]], ["note"])
        unmapped = plan["resource_evidence"]["booking"]["unmapped_fields"]
        self.assertEqual(unmapped[0]["name"], "slot")
        self.assertIn("timerange", unmapped[0]["reason"])


class ReadOnlySurfaceTests(unittest.TestCase):
    """A list surface with no write affordance is page content, not a table schema."""

    def test_a_read_only_table_becomes_no_resource(self):
        plan = adapt(wfx.read_only_surface_spec())
        self.assertEqual(plan["resources"], [])
        self.assertIn("report_row", plan["unmapped_entities"])
        self.assertIn("no create/update/delete evidence", plan["unmapped_entities"]["report_row"]["reason"])
        self.assertEqual(plan["project"]["project_type"], "frontend_only")

    def test_read_only_entity_records_its_unmapped_fields(self):
        plan = adapt(wfx.read_only_surface_spec())
        entity = plan["unmapped_entities"]["report_row"]
        self.assertEqual(entity["mapped_fields"], ["month", "revenue"])
        self.assertEqual(entity["fields"], [])
        self.assertIn("report table", entity["evidence_surfaces"])


class NavigationTests(unittest.TestCase):
    """Unresolved destinations are listed, never dropped and never guessed."""

    def setUp(self):
        self.spec = unresolved_link_spec()
        self.plan = adapt(self.spec)
        self.report = validate_plan(self.plan, self.spec)

    def test_plan_is_valid(self):
        self.assertTrue(self.report.ok, self.report.issues)

    def test_internal_and_external_targets_are_separated(self):
        unresolved_routes = {item["route"] for item in self.plan["navigation"]["unresolved"]}
        self.assertEqual(unresolved_routes, {"/private/", "/gone/"})
        external = {item["target"] for item in self.plan["navigation"]["external"]}
        self.assertEqual(external, {"https://other.test/"})
        # Three in-site destinations stay in the menu; the off-site one is listed
        # separately because it was never visited.
        self.assertEqual(len(self.plan["navigation"]["primary"]), 3)

    def test_unresolved_items_explain_themselves(self):
        for item in self.plan["navigation"]["unresolved"]:
            self.assertFalse(item["resolved"])
            self.assertTrue(item.get("reason"), item)

    def test_dropping_an_unresolved_destination_is_an_error(self):
        plan = corrupted(self.plan)
        plan["navigation"]["unresolved"] = [item for item in plan["navigation"]["unresolved"] if item["route"] != "/gone/"]
        report = validate_plan(plan)
        self.assertIn("nav.unlisted_unresolved", codes(report))

    def test_a_declared_page_left_unresolved_is_an_error(self):
        plan = corrupted(self.plan)
        plan["navigation"]["primary"][0]["resolved"] = False
        report = validate_plan(plan)
        self.assertIn("nav.resolved_page_left_unresolved", codes(report))

    def test_a_resolved_item_must_name_a_declared_page(self):
        plan = corrupted(self.plan)
        plan["navigation"]["primary"][0]["page_id"] = "page-imaginary"
        report = validate_plan(plan)
        self.assertIn("nav.unknown_page_id", codes(report))


class ProvenanceTests(unittest.TestCase):
    """Observed, inferred and unknown stay distinguishable all the way through."""

    def test_page_purpose_basis_is_never_upgraded(self):
        spec = wfx.docs_spec()
        plan = adapt(spec)
        for source_page in spec["pages"]:
            planned = page_by_id(plan, source_page["id"])
            self.assertEqual(planned["purpose"]["basis"], source_page["purpose"]["basis"])
            self.assertEqual(planned["layout"]["basis"], source_page["layout"]["basis"])

    def test_inferred_purpose_keeps_its_confidence(self):
        spec = wfx.speculative_purpose_spec()
        plan = adapt(spec)
        page = plan["pages"][0]
        self.assertEqual(page["purpose"]["basis"], BASIS_UNKNOWN)
        self.assertEqual(page["purpose"]["value"], "unknown")
        self.assertEqual(page["layout"]["basis"], BASIS_INFERRED)
        self.assertIsNotNone(page["layout"]["confidence"])

    def test_changing_a_basis_between_spec_and_plan_is_an_error(self):
        spec = wfx.docs_spec()
        plan = corrupted(adapt(spec))
        index = next(position for position, page in enumerate(plan["pages"]) if page["id"] == "page-root")
        page = plan["pages"][index]
        page["purpose"]["basis"] = BASIS_OBSERVED
        page["purpose"]["evidence"] = [{"kind": "page", "ref": page["url"], "page": page["url"]}]
        report = validate_plan(plan, spec)
        self.assertIn("provenance.basis_changed", codes(report))
        self.assertEqual(paths_for(report, "provenance.basis_changed"), [f"$.pages[{index}].purpose.basis"])

    def test_observed_value_without_evidence_is_an_error(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        page_by_id(plan, "page-root")["title"] = {"value": "Guessed", "basis": BASIS_OBSERVED}
        report = validate_plan(plan)
        self.assertIn("provenance.observed_without_evidence", codes(report))

    def test_inferred_value_without_confidence_is_an_error(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        plan["project"]["type_basis"] = {"value": "frontend_only", "basis": BASIS_INFERRED}
        report = validate_plan(plan)
        self.assertIn("provenance.inferred_without_confidence", codes(report))

    def test_asset_without_a_source_page_is_an_error(self):
        spec = asset_spec()
        plan = corrupted(adapt(spec))
        plan["assets"]["images"][0]["source_pages"] = []
        report = validate_plan(plan)
        self.assertIn("asset.missing_provenance", codes(report))

    def test_evidence_may_not_name_a_page_the_plan_does_not_declare(self):
        plan = corrupted(adapt(asset_spec()))
        plan["assets"]["images"][0]["evidence"][0]["page"] = "https://a.test/elsewhere/"
        report = validate_plan(plan)
        self.assertIn("evidence.unknown_page", codes(report))


class InventionProtectionTests(unittest.TestCase):
    """Every way a plan can claim more than its specification supports."""

    def setUp(self):
        self.spec = wfx.dashboard_spec()
        self.plan = adapt(self.spec)
        self.assertGreater(len(self.plan["resources"]), 0)

    def test_an_undeclared_resource_is_an_error(self):
        plan = corrupted(self.plan)
        plan["resources"].append(
            {"name": "invoice", "api_path": "invoices", "page": "", "components": [], "fields": [{"name": "total", "type": "decimal", "required": False}]}
        )
        report = validate_plan(plan, self.spec)
        self.assertIn("resource.undeclared", codes(report))

    def test_an_undeclared_field_is_an_error(self):
        plan = corrupted(self.plan)
        order = next(resource for resource in plan["resources"] if resource["name"] == "order")
        order["fields"].append({"name": "shipped_at", "type": "datetime", "required": False})
        report = validate_plan(plan, self.spec)
        self.assertIn("resource.field_undeclared", codes(report))

    def test_a_resource_may_not_collide_with_a_page_route(self):
        plan = corrupted(self.plan)
        plan["resources"].append(
            {"name": "orders", "api_path": "orders", "page": "", "components": [], "fields": [{"name": "total", "type": "decimal"}]}
        )
        report = validate_plan(plan, self.spec)
        self.assertIn("resource.page_collision", codes(report))

    def test_an_undeclared_page_is_an_error(self):
        plan = corrupted(self.plan)
        extra = copy.deepcopy(plan["pages"][0])
        extra["id"] = "page-invented"
        extra["route"] = "/invented/"
        extra["url"] = "https://dash.example.test/invented/"
        plan["pages"].append(extra)
        plan["capabilities"]["page_count"] = len(plan["pages"])
        report = validate_plan(plan, self.spec)
        self.assertIn("pages.undeclared", codes(report))

    def test_a_dropped_page_is_an_error(self):
        plan = corrupted(self.plan)
        plan["pages"] = [page for page in plan["pages"] if page["id"] != "page-customers"]
        plan["routes"] = [route for route in plan["routes"] if route["page_id"] != "page-customers"]
        plan["capabilities"]["page_count"] = len(plan["pages"])
        report = validate_plan(plan, self.spec)
        self.assertIn("pages.missing_from_plan", codes(report))

    def test_a_page_route_cannot_move(self):
        spec = wfx.docs_spec()
        plan = corrupted(adapt(spec))
        page_by_id(plan, "page-guides")["route"] = "/documentation/"
        report = validate_plan(plan, spec)
        self.assertIn("route.missing_from_plan", codes(report))

    def test_duplicate_routes_are_an_error(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        plan["routes"].append(dict(plan["routes"][0]))
        report = validate_plan(plan)
        self.assertIn("route.duplicate", codes(report))

    def test_a_route_must_belong_to_the_page_that_declares_it(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        plan["routes"][0]["page_id"] = plan["pages"][0]["id"] if plan["routes"][0]["page_id"] != plan["pages"][0]["id"] else plan["pages"][1]["id"]
        report = validate_plan(plan)
        self.assertIn("route.page_mismatch", codes(report))

    def test_a_relative_route_is_an_error(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        plan["routes"][0]["path"] = "guides/"
        report = validate_plan(plan)
        self.assertIn("route.invalid", codes(report))

    def test_a_plan_without_unknowns_is_an_error(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        plan["unknowns"] = []
        report = validate_plan(plan)
        self.assertIn("unknown.missing", codes(report))

    def test_a_resource_without_fields_is_an_error(self):
        plan = corrupted(adapt(wfx.dashboard_spec()))
        plan["resources"][0]["fields"] = []
        report = validate_plan(plan)
        self.assertIn("resource.no_fields", codes(report))

    def test_an_unsupported_field_type_is_an_error(self):
        plan = corrupted(adapt(wfx.dashboard_spec()))
        plan["resources"][0]["fields"][0]["type"] = "timerange"
        report = validate_plan(plan)
        self.assertIn("resource.field_unknown_type", codes(report))


class ProjectTypeTests(unittest.TestCase):
    """The declared type must agree with the resource inventory, both ways."""

    def test_frontend_only_cannot_declare_resources(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        plan["resources"] = [{"name": "page", "api_path": "pages", "page": "", "components": [], "fields": [{"name": "slug", "type": "str"}]}]
        report = validate_plan(plan)
        self.assertIn("project.type_inconsistent", codes(report))

    def test_full_stack_cannot_declare_no_resources(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        plan["project"]["project_type"] = "full_stack"
        report = validate_plan(plan)
        self.assertIn("project.type_inconsistent", codes(report))

    def test_an_unknown_project_type_is_an_error(self):
        plan = corrupted(adapt(wfx.docs_spec()))
        plan["project"]["project_type"] = "microservice"
        report = validate_plan(plan)
        self.assertIn("project.type", codes(report))

    def test_capabilities_must_match_the_inventory(self):
        plan = corrupted(adapt(wfx.dashboard_spec()))
        plan["capabilities"]["resource_count"] = 7
        report = validate_plan(plan)
        self.assertIn("capabilities.resource_count", codes(report))


class PipelineReadinessTests(unittest.TestCase):
    """Phase 4 reports what today's pipeline cannot render instead of inventing."""

    def test_documentation_plan_is_not_ready_and_says_why(self):
        plan = adapt(wfx.docs_spec())
        readiness = pipeline_readiness(plan)
        self.assertFalse(readiness["ready"])
        self.assertTrue(readiness["reasons"])
        self.assertTrue(readiness["required_in_phase5"])
        with self.assertRaises(PlanBuildError) as raised:
            assert_pipeline_ready(plan)
        self.assertEqual(raised.exception.reason, "pipeline_incompatible")
        self.assertIn("at least one resource", str(raised.exception))

    def test_dashboard_plan_is_ready_for_todays_pipeline(self):
        plan = adapt(wfx.dashboard_spec())
        readiness = pipeline_readiness(plan)
        self.assertTrue(readiness["ready"], readiness["reasons"])
        self.assertIs(assert_pipeline_ready(plan), plan)

    def test_pages_that_outnumber_resources_are_called_out(self):
        spec = wfx.dashboard_spec()
        plan = adapt(spec)
        plan["capabilities"]["current_shell_support"]["supported"] = True
        readiness = pipeline_readiness(plan)
        # Two dashboards pages, two resources: tabs and pages coincide here, so
        # nothing is lost. Adding a page without a resource must be reported.
        self.assertTrue(readiness["ready"])
        extra = copy.deepcopy(plan["pages"][0])
        extra["id"] = "page-settings"
        extra["route"] = "/settings/"
        plan["pages"].append(extra)
        self.assertFalse(pipeline_readiness(plan)["ready"])


class StructuredPlannerTests(unittest.TestCase):
    """The structured path produces the planner's plan dict without the lexical gate."""

    def setUp(self):
        self.spec = wfx.docs_spec()
        self.plan = adapt(self.spec)
        self.generation = to_generation_plan(self.plan)

    def test_plan_dict_keeps_the_planner_contract_keys(self):
        for key in ("project_name", "description", "project_type", "resource", "resources", "domain_planned", "scaffold", "backend_tasks", "frontend_tasks", "website"):
            self.assertIn(key, self.generation)
        self.assertEqual(self.generation["project_name"], self.plan["project"]["name"])

    def test_the_url_is_not_the_description(self):
        self.assertNotIn("https://docs.example.test", self.generation["description"])
        self.assertNotEqual(self.generation["description"], self.spec["source"]["url"])
        self.assertIn("4 page(s)", self.generation["description"])
        self.assertIn("no database resources", self.generation["description"])

    def test_the_declared_project_type_wins_over_lexical_classification(self):
        # The natural-language classifier would call an unrecognised sentence
        # full_stack. The plan declares frontend_only and that is what ships.
        self.assertEqual(project_contract.classify_project_type(self.generation["description"]), "full_stack")
        self.assertEqual(self.generation["project_type"], "frontend_only")
        self.assertEqual(self.generation["scaffold"], "static")
        self.assertEqual(self.generation["resources"], [])
        self.assertFalse(self.generation["domain_planned"])

    def test_page_ids_and_routes_are_preserved_in_the_handoff(self):
        website = self.generation["website"]
        self.assertEqual(
            {page["id"]: page["route"] for page in website["pages"]},
            {page["id"]: page["route"] for page in self.plan["pages"]},
        )
        self.assertEqual(
            {(route["path"], route["page_id"]) for route in website["routes"]},
            {(route["path"], route["page_id"]) for route in self.plan["routes"]},
        )

    def test_navigation_and_unknowns_survive_the_handoff(self):
        website = self.generation["website"]
        self.assertEqual(
            [(item["target"], item["page_id"]) for item in website["navigation"]["primary"]],
            [(item["target"], item["page_id"]) for item in self.plan["navigation"]["primary"]],
        )
        self.assertEqual(len(website["unknowns"]), len(self.plan["unknowns"]))

    def test_dashboard_handoff_names_its_resources(self):
        generation = to_generation_plan(adapt(wfx.dashboard_spec()))
        self.assertEqual(generation["project_type"], "full_stack")
        self.assertEqual([resource["name"] for resource in generation["resources"]], ["customer", "order"])
        self.assertEqual(generation["resource"], "customer")
        self.assertEqual(generation["scaffold"], "crud")
        self.assertTrue(generation["domain_planned"])

    def test_the_existing_domain_contract_consumes_a_resource_plan_unchanged(self):
        generation = to_generation_plan(adapt(wfx.dashboard_spec()))
        contract = contract_from_plan(generation)
        self.assertEqual([resource.name for resource in contract.resources], ["customer", "order"])
        self.assertEqual([resource.page_name for resource in contract.resources], ["CustomerPage", "OrderPage"])

    def test_a_resource_free_plan_is_refused_without_inventing_one(self):
        """Phase 4 readiness still stops a plan the tab-per-resource shell cannot draw.

        Phase 5 gave the domain contract a legal zero-resource frontend-only mode (the
        explicit ``scaffold == "static"`` opt-in), so the contract no longer raises for
        this plan. What must not change is that nothing is invented: readiness refuses
        the plan for the F20 pipeline, and the contract stays empty.
        """
        generation = to_generation_plan(adapt(wfx.docs_spec()))
        with self.assertRaises(PlanBuildError):
            assert_pipeline_ready(adapt(wfx.docs_spec()))
        contract = contract_from_plan(generation)
        self.assertEqual(contract.resources, [])
        self.assertEqual(contract.resource, "")

    def test_an_invalid_plan_is_never_handed_off(self):
        broken = corrupted(self.plan)
        broken["pages"] = []
        with self.assertRaises(PlanBuildError) as raised:
            to_generation_plan(broken)
        self.assertEqual(raised.exception.reason, "invalid_plan")

    def test_the_structured_path_never_uses_the_prose_contract(self):
        """The whole point: no lexical plural coverage for URL input."""
        for name in ("adapter", "planner", "validator", "report"):
            source = (ROOT / "website_plan" / f"{name}.py").read_text(encoding="utf-8")
            self.assertNotIn("from core.project_contract", source, f"website_plan/{name}.py imported the prose contract")
            self.assertNotIn("import core.project_contract", source, f"website_plan/{name}.py imported the prose contract")
        with mock.patch.object(project_contract, "validate_plan", side_effect=AssertionError("prose contract used")):
            with mock.patch.object(project_contract, "validate_resources", side_effect=AssertionError("prose contract used")):
                plan = adapt(wfx.dashboard_spec())
                generation = to_generation_plan(plan)
        self.assertEqual(generation["project_type"], "full_stack")

    def test_describe_mentions_the_pages_not_the_url(self):
        text = describe(self.plan)
        self.assertIn("4 page(s)", text)
        self.assertIn("/guides/", text)
        self.assertNotIn("https://", text)


class InvariantTests(unittest.TestCase):
    """Each promised invariant must name a check that actually exists."""

    def test_invariants_are_unique_and_documented(self):
        identifiers = [identifier for identifier, _statement, _code in INVARIANTS]
        self.assertEqual(len(identifiers), len(set(identifiers)))
        self.assertEqual(len(INVARIANTS), 10)

    def test_every_invariant_names_a_validator_code(self):
        source = (ROOT / "website_plan" / "validator.py").read_text(encoding="utf-8")
        for identifier, statement, code in INVARIANTS:
            self.assertIn(f'"{code}"', source, f"{identifier} names validator code '{code}', which is never emitted")
            self.assertTrue(statement)

    def test_the_real_plans_never_trip_their_own_invariants(self):
        for label, spec in (("docs", wfx.docs_spec()), ("marketing", wfx.marketing_spec()), ("dashboard", wfx.dashboard_spec())):
            report = validate_plan(adapt(spec), spec)
            self.assertTrue(report.ok, f"{label}: {report.issues}")
            self.assertEqual(report.errors, [])


class RealSpecificationTests(unittest.TestCase):
    """Two or more actual Phase 3 artifacts, not synthetic input."""

    @classmethod
    def setUpClass(cls):
        cls.specs = wfx.real_specs()
        if len(cls.specs) < 2:
            raise unittest.SkipTest("Phase 3 artifacts are not present on this checkout")

    def test_every_real_specification_adapts_and_validates(self):
        for label, spec in self.specs.items():
            with self.subTest(site=label):
                plan = adapt(spec)
                report = validate_plan(plan, spec)
                self.assertTrue(report.ok, f"{label}: {report.issues}")

    def test_every_inspected_page_survives_with_its_route(self):
        for label, spec in self.specs.items():
            with self.subTest(site=label):
                plan = adapt(spec)
                self.assertEqual(
                    {page["id"]: page["route"] for page in plan["pages"]},
                    {page["id"]: page["route"] for page in spec["pages"]},
                )

    def test_documentation_pages_are_not_turned_into_crud_resources(self):
        for label, spec in self.specs.items():
            with self.subTest(site=label):
                plan = adapt(spec)
                declared = {snake(entity["name"]) for entity in spec.get("entities") or []}
                for resource in plan["resources"]:
                    self.assertIn(resource["name"], declared)
                    self.assertNotIn(f"/{resource['name']}/", {page["route"] for page in plan["pages"]})
                # none of these sites advertises a write surface, so no table may appear
                self.assertEqual(plan["resources"], [], f"{label} declared resources for a read-only site")

    def test_the_prose_contract_could_not_have_planned_these_sites(self):
        """Why Phase 4 needs a structured path: the prose contract invents a table."""
        spec = next(iter(self.specs.values()))
        plan = adapt(spec)
        generation = to_generation_plan(plan)
        self.assertEqual(generation["resources"], [])
        contract_plan = project_contract.validate_plan(generation, generation["description"])
        self.assertFalse(contract_plan["domain_planned"])
        self.assertTrue(contract_plan["resources"], "the prose contract should have substituted a default resource")

    def test_artifact_files_are_written_and_reloadable(self):
        label, spec = next(iter(self.specs.items()))
        plan = adapt(spec)
        report = validate_plan(plan, spec)
        with tempfile.TemporaryDirectory() as directory:
            from website_plan import write_artifacts

            plan_path, summary_path, validation_path = write_artifacts(plan, report, directory, spec_path=label)
            reloaded = json.loads(Path(plan_path).read_text(encoding="utf-8"))
            self.assertEqual(reloaded, plan)
            self.assertTrue(Path(summary_path).read_text(encoding="utf-8").startswith("# Website plan:"))
            self.assertTrue(json.loads(Path(validation_path).read_text(encoding="utf-8"))["ok"])

    def test_markdown_summary_states_the_limitation(self):
        label, spec = next(iter(self.specs.items()))
        text = to_markdown(adapt(spec))
        self.assertIn("current pipeline can consume this plan: **no**", text)
        self.assertIn("Phase 5", text)


class CommandLineTests(unittest.TestCase):
    """The CLI is the way an operator produces these plans."""

    def test_specification_to_plan_end_to_end(self):
        spec_path = wfx.REAL_SPECS["python.org"]
        if not spec_path.exists():
            spec_path = ROOT / "f22_audit" / "mozilla.org" / "spec" / "website_spec.json"
        if not spec_path.exists():
            self.skipTest("no Phase 3 artifact to plan from")
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, "-m", "website_plan", str(spec_path), "--out", directory, "--generation-plan"],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            plan = json.loads((Path(directory) / "website_plan.json").read_text(encoding="utf-8"))
            report = json.loads((Path(directory) / "plan_validation.json").read_text(encoding="utf-8"))
            generation = json.loads((Path(directory) / "planner_input.json").read_text(encoding="utf-8"))
            self.assertTrue(report["ok"], report)
            self.assertEqual(len(plan["pages"]), len(generation["website"]["pages"]))
            self.assertEqual(plan["project"]["project_type"], "frontend_only")

    def test_missing_input_is_reported_without_a_traceback(self):
        result = subprocess.run(
            [sys.executable, "-m", "website_plan", "does/not/exist.json"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("input not found", result.stderr)
        self.assertNotIn("Traceback", result.stderr or "")


class NaturalLanguagePlannerRegressionTests(unittest.TestCase):
    """The existing prose planner must behave exactly as it did before Phase 4."""

    def _plan(self, name, resources, backend=("Model the resource",), frontend=("Build the UI",)):
        return {"project_name": name, "resources": resources, "backend_tasks": list(backend), "frontend_tasks": list(frontend)}

    def test_full_stack_single_resource_request_is_unchanged(self):
        plan = project_contract.validate_plan(
            self._plan("Simple Todo App", [{"name": "todo", "fields": [{"name": "title", "type": "str", "required": True}, {"name": "done", "type": "bool"}]}]),
            "Build a simple todo app with a React frontend and a Django REST API",
        )
        self.assertEqual(plan["project_type"], "full_stack")
        self.assertEqual(plan["resource"], "todo")
        self.assertEqual(plan["scaffold"], "crud")
        self.assertTrue(plan["domain_planned"])
        self.assertEqual([resource["name"] for resource in plan["resources"]], ["todo"])

    def test_api_only_request_still_drops_frontend_tasks(self):
        plan = project_contract.validate_plan(
            self._plan("Book API", [{"name": "book", "fields": [{"name": "title", "type": "str"}, {"name": "author", "type": "str"}]}]),
            "Build a REST API for books with Django",
        )
        self.assertEqual(plan["project_type"], "api_only")
        self.assertEqual(plan["frontend_tasks"], [])

    def test_frontend_only_request_is_unchanged(self):
        plan = project_contract.validate_plan(
            self._plan("Notes", [{"name": "note", "fields": [{"name": "body", "type": "text"}]}]),
            "Create a notes app with a React frontend",
        )
        self.assertEqual(plan["project_type"], "frontend_only")
        self.assertEqual(plan["scaffold"], "crud")

    def test_multi_resource_request_is_unchanged(self):
        plan = project_contract.validate_plan(
            self._plan(
                "Shop",
                [
                    {"name": "product", "fields": [{"name": "name", "type": "str"}, {"name": "price", "type": "decimal"}]},
                    {"name": "order", "fields": [{"name": "total", "type": "decimal"}, {"name": "product_id", "type": "int", "relation": "fk", "related_to": "product"}]},
                ],
            ),
            "A shopping app with products and orders, React and Django",
        )
        self.assertEqual(sorted(resource["name"] for resource in plan["resources"]), ["order", "product"])
        self.assertEqual(plan["project_type"], "full_stack")

    def test_lexical_coverage_still_rejects_a_missing_entity(self):
        with self.assertRaises(ValueError) as raised:
            project_contract.validate_plan(
                self._plan("Library", [{"name": "book", "fields": [{"name": "title", "type": "str"}]}]),
                "A library app with books and authors",
            )
        self.assertIn("author", str(raised.exception))

    def test_an_invalid_project_name_is_still_rejected(self):
        with self.assertRaises(ValueError) as raised:
            project_contract.validate_plan(
                self._plan("Example Docs (reconstruction)", [{"name": "note", "fields": [{"name": "body", "type": "text"}]}]),
                "A notes app",
            )
        self.assertIn("project_name", str(raised.exception))

    def test_project_type_classification_is_unchanged(self):
        cases = {
            "Build a simple todo app": "full_stack",
            "Build a REST API for books": "api_only",
            "Create a React frontend": "frontend_only",
            "A Django API with a React frontend": "full_stack",
        }
        for request, expected in cases.items():
            self.assertEqual(project_contract.classify_project_type(request), expected, request)


if __name__ == "__main__":
    unittest.main()
