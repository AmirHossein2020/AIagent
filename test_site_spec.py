"""Tests for the WebsiteSpec builder and validator (Phase 3).

Most of these are provenance tests, because provenance is the property this layer
exists to protect: a specification that quietly promotes a guess to an observed
fact, invents a destination, merges two pages into one, or drops source evidence is
worse than no specification at all. Each test names the specific failure it blocks.
"""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from site_inspection.model import BASIS_INFERRED, BASIS_OBSERVED, BASIS_UNKNOWN, walk_facts
from site_spec import build_spec, to_json, to_markdown, validate_spec, write_artifacts
from site_spec.builder import SpecBuildError
from site_spec.normalize import page_ids
from site_spec_tests import fixtures as fx

HOME = fx.HOME
ABOUT = fx.ABOUT
DOCS = fx.DOCS


def codes(report):
    return sorted({issue.code for issue in report.issues})


def paths_for(report, code):
    return sorted(issue.path for issue in report.issues if issue.code == code)


def build(pages, **kwargs):
    return build_spec(fx.inspection(pages, **kwargs))


class SinglePageTests(unittest.TestCase):
    """One page is a legitimate site; it must not borrow evidence from nowhere."""

    def test_single_page_spec_is_valid(self):
        spec = build_spec(fx.single_page_site(), artifacts=["site_inspection_artifacts/site/inspection.json"])
        report = validate_spec(spec)
        self.assertTrue(report.ok, report.issues)
        self.assertEqual(len(spec["pages"]), 1)
        self.assertEqual(spec["pages"][0]["id"], "page-root")
        self.assertEqual(spec["pages"][0]["route"], "/")
        self.assertEqual(spec["source"]["inspection_artifacts"], ["site_inspection_artifacts/site/inspection.json"])

    def test_single_page_has_no_cross_page_components(self):
        spec = build_spec(fx.single_page_site())
        # A component "shared across pages" cannot exist on one page. The header/footer
        # nav regions are still single-page regions, and must not claim coverage of 2.
        for component in spec["components"]:
            self.assertEqual(len(component["appears_on"]), 1, component)

    def test_single_page_identity_comes_from_the_page(self):
        spec = build_spec(fx.single_page_site())
        title = spec["identity"]["title"]
        self.assertEqual(title["basis"], BASIS_OBSERVED)
        self.assertEqual(title["value"], "Single Page Fixture")
        self.assertTrue(title["evidence"])
        self.assertEqual(spec["identity"]["language"]["value"], "en")


class MultiPageTests(unittest.TestCase):
    def setUp(self):
        self.spec = build_spec(fx.multi_page_site())
        self.report = validate_spec(self.spec)

    def test_every_inspected_page_is_represented_once(self):
        self.assertEqual(
            [page["url"] for page in self.spec["pages"]], sorted([HOME, ABOUT, DOCS])
        )
        self.assertEqual(self.report.errors, [])

    def test_shared_header_and_footer_are_detected(self):
        ids = set(page["id"] for page in self.spec["pages"])
        nav = [item for item in self.spec["components"] if item["kind"] in ("navigation", "footer-navigation")]
        self.assertTrue(nav, "a repeated nav region must become a component candidate")
        self.assertEqual(len(nav), 2, [item["id"] for item in nav])
        for component in nav:
            self.assertEqual(set(component["appears_on"]), ids)
            self.assertEqual(component["grouping"]["value"], "identical")
            self.assertEqual(component["grouping"]["basis"], BASIS_OBSERVED)

    def test_primary_and_footer_navigation_are_separated(self):
        architecture = self.spec["information_architecture"]
        self.assertEqual(
            [item["label"] for item in architecture["primary_nav"]], ["Home", "About", "Docs", "External"]
        )
        self.assertEqual(
            [item["label"] for item in architecture["footer_nav"]], ["Contact", "Privacy"]
        )

    def test_internal_navigation_targets_resolve_to_page_ids(self):
        items = {
            item["target"]: item
            for item in (
                self.spec["information_architecture"]["primary_nav"]
                + self.spec["information_architecture"]["footer_nav"]
            )
        }
        self.assertEqual(items["/about/"]["target_page_id"], "page-about")
        self.assertTrue(items["/about/"]["resolved"])
        self.assertEqual(items["/docs/"]["target_page_id"], "page-docs")
        # An external host is never resolved to one of our pages.
        self.assertFalse(items["https://example.com/elsewhere"]["resolved"])
        self.assertEqual(items["https://example.com/elsewhere"]["target_page_id"], "")

    def test_navigation_items_keep_their_evidence(self):
        for item in self.spec["information_architecture"]["primary_nav"]:
            self.assertEqual(item["basis"], BASIS_OBSERVED)
            self.assertTrue(item["evidence"])
            for reference in item["evidence"]:
                self.assertIn(reference["page"], {HOME, ABOUT, DOCS})

    def test_site_title_comes_from_the_landing_page_not_the_first_alphabetical_one(self):
        spec = build_spec(
            fx.inspection(
                [
                    fx.page(HOME, title="About | Fixture", sections=[fx.section("main", heading="h1: About")]),
                    fx.page(fx.DOCS, title="Docs | Fixture", depth=1),
                ],
                entry_url=fx.DOCS,
            )
        )
        self.assertEqual(spec["identity"]["title"]["value"], "Docs | Fixture")

    def test_page_hierarchy_is_declared_and_valid(self):
        by_id = {page["id"]: page for page in self.spec["pages"]}
        self.assertIsNone(by_id["page-root"]["parent_id"])
        self.assertEqual(by_id["page-about"]["parent_id"], "page-root")
        self.assertEqual(by_id["page-docs"]["parent_id"], "page-root")
        self.assertEqual(self.report.summary().get("ref.parent_unknown"), None)

    def test_route_tree_lists_the_inventory(self):
        tree = self.spec["information_architecture"]["route_tree"]
        self.assertEqual(tree["page_id"], "page-root")
        self.assertEqual([child["path"] for child in tree["children"]], ["/about", "/docs"])
        self.assertEqual(tree["children"][0]["page_id"], "page-about")

    def test_shared_design_tokens_are_separated_from_page_specific_ones(self):
        design = self.spec["design"]
        self.assertIn("#222222", design["shared_colours"])
        self.assertEqual([entry["value"] for entry in design["palette_raw"]][0], "#222222")
        self.assertEqual(design["palette_raw"][0]["measured_as"], ["rgb(34, 34, 34)"])
        # Measured colours keep every spelling they were observed as.
        self.assertEqual(design["palette_roles"]["surface"]["value"], "#ffffff")
        self.assertEqual(design["palette_roles"]["surface"]["basis"], BASIS_OBSERVED)

    def test_facts_and_evidence_survive_the_build(self):
        for path, item in walk_facts(self.spec):
            if item.get("basis") == BASIS_OBSERVED:
                self.assertTrue(item.get("evidence"), f"observed fact without evidence at {path}")
            if item.get("basis") == BASIS_INFERRED:
                self.assertIsNotNone(item.get("confidence"), path)

    def test_evidence_points_at_a_real_inspected_page(self):
        inspected = {page["url"] for page in self.spec["pages"]}
        for path, item in walk_facts(self.spec):
            for reference in item.get("evidence") or []:
                if reference.get("page"):
                    self.assertIn(reference["page"], inspected, f"{path} cites {reference['page']}")


class LayoutTests(unittest.TestCase):
    def test_different_layouts_do_not_share_components(self):
        spec = build(
            [
                fx.page(
                    HOME,
                    title="Home",
                    sections=[fx.section("main .hero", heading="h1: Home", role="hero")],
                    nav_regions=[fx.nav_region("header nav", fx.PRIMARY_LINKS)],
                ),
                fx.page(
                    DOCS,
                    title="Docs",
                    depth=1,
                    discovered_on=HOME,
                    sections=[fx.section("main .table", heading="h2: Documents")],
                    nav_regions=[fx.nav_region("aside nav", fx.FOOTER_LINKS)],
                ),
            ]
        )
        self.assertTrue(validate_spec(spec).ok)
        component_ids = [item["id"] for item in spec["components"]]
        # Sections that exist on one page only are not component candidates at all.
        self.assertFalse([item for item in component_ids if item.startswith("section-")], component_ids)
        for component in spec["components"]:
            self.assertEqual(len(component["appears_on"]), 1)

    def test_layout_order_is_recorded_as_an_inferred_fact(self):
        spec = build_spec(fx.multi_page_site())
        page = next(item for item in spec["pages"] if item["id"] == "page-root")
        layout = page["layout"]
        self.assertEqual(layout["basis"], BASIS_INFERRED)
        self.assertIn("hero", layout["value"])
        # One evidence reference per section, so the order claim is checkable.
        self.assertEqual(len(layout["evidence"]), len(page["sections"]))

    def test_purpose_is_inferred_and_never_dressed_up_as_observed(self):
        spec = build_spec(fx.multi_page_site())
        for page in spec["pages"]:
            purpose = page["purpose"]
            self.assertIn(purpose["basis"], (BASIS_INFERRED, BASIS_UNKNOWN), page["id"])
            if purpose["basis"] == BASIS_INFERRED:
                self.assertIsNotNone(purpose.get("confidence"))
                self.assertTrue(purpose.get("note"))


class CrossPageRuleTests(unittest.TestCase):
    """The documented rules, tested directly rather than through a real site."""

    def test_per_page_anchor_links_do_not_split_a_shared_menu(self):
        # "Skip to content" points at a different anchor on every page; before the
        # rule it made three identical site-wide menus look page-specific.
        def pages_for(page_url, anchor):
            return [
                fx.link("Home", HOME, css="header nav a"),
                fx.link("Skip to content", f"{page_url}#{anchor}", css="header nav a"),
                fx.link("About", ABOUT, css="header nav a"),
            ]

        spec = build(
            [
                fx.page(HOME, title="Home", nav_regions=[fx.nav_region("header nav", pages_for(HOME, "content"))]),
                fx.page(ABOUT, title="About", depth=1, discovered_on=HOME,
                        nav_regions=[fx.nav_region("header nav", pages_for(ABOUT, "main"))]),
            ]
        )
        nav = [item for item in spec["components"] if item["kind"] == "navigation"]
        self.assertEqual(len(nav), 1, nav)
        self.assertEqual(nav[0]["appears_on"], ["page-about", "page-root"])
        self.assertEqual(nav[0]["grouping"]["value"], "identical")
        # The anchor is still recorded on the component, just not as a destination.
        self.assertIn("Skip to content", nav[0]["labels"])
        self.assertIn("#", nav[0]["link_targets"])
        self.assertNotIn("#", [item["target"] for item in spec["information_architecture"]["primary_nav"]])

    def test_a_repeated_link_set_in_header_and_footer_stays_two_components(self):
        links = [fx.link("Home", HOME, css="header nav a"), fx.link("About", ABOUT, css="header nav a")]
        regions = [
            fx.nav_region("header nav", links, region="nav"),
            fx.nav_region("footer", links, region="footer"),
        ]
        spec = build(
            [
                fx.page(HOME, title="Home", nav_regions=regions),
                fx.page(ABOUT, title="About", depth=1, discovered_on=HOME, nav_regions=regions),
            ]
        )
        nav = [item for item in spec["components"] if item["kind"] in ("navigation", "footer-navigation")]
        self.assertEqual(len(nav), 2, [item["id"] for item in nav])
        self.assertEqual(sorted(item["kind"] for item in nav), ["footer-navigation", "navigation"])
        # The header menu, not the footer copy of it, is the primary navigation.
        self.assertEqual(spec["components"][0]["kind"], "navigation")
        self.assertEqual(len(spec["information_architecture"]["primary_nav"]), 2)

    def test_external_links_never_resolve_to_our_pages(self):
        # Same path, different host: a cross-origin link must not become an internal one.
        spec = build(
            [
                fx.page(
                    HOME,
                    title="Home",
                    nav_regions=[fx.nav_region("header nav", [fx.link("Home elsewhere", "https://mirror.test/")])],
                )
            ]
        )
        item = spec["information_architecture"]["primary_nav"][0]
        self.assertEqual(item["target"], "https://mirror.test/")
        self.assertFalse(item["resolved"])
        self.assertEqual(item["target_page_id"], "")
        self.assertNotIn("nav.unresolved_internal_target", codes(validate_spec(spec)))

    def test_nearly_identical_menus_merge_and_record_their_similarity(self):
        common = [fx.link(f"Link {index}", f"{HOME}page-{index}", css="header nav a") for index in range(10)]
        extra = [fx.link("Login", f"{HOME}login", css="header nav a")]
        spec = build(
            [
                fx.page(HOME, title="Home", nav_regions=[fx.nav_region("header nav", common)]),
                fx.page(ABOUT, title="About", depth=1, discovered_on=HOME,
                        nav_regions=[fx.nav_region("header nav", common + extra)]),
            ]
        )
        nav = [item for item in spec["components"] if item["kind"] == "navigation"]
        self.assertEqual(len(nav), 1, "10 shared links of 11 must group, not split")
        grouping = nav[0]["grouping"]
        self.assertEqual(grouping["basis"], BASIS_INFERRED)
        # jaccard 10/11 = 0.909, stored at the Fact model's two-decimal precision.
        self.assertAlmostEqual(grouping["confidence"], 0.91, places=2)
        self.assertIn("Jaccard", grouping["note"])

    def test_dissimilar_menus_are_not_merged(self):
        spec = build(
            [
                fx.page(HOME, title="Home", nav_regions=[fx.nav_region("header nav", [fx.link("A", "/a")])]),
                fx.page(ABOUT, title="About", depth=1, discovered_on=HOME,
                        nav_regions=[fx.nav_region("header nav", [fx.link("B", "/b")])]),
            ]
        )
        # Two unrelated one-page menus must not be presented as one shared component.
        nav = [item for item in spec["components"] if item["kind"] == "navigation"]
        self.assertEqual(nav, [])
        regions = spec["analysis"]["shared_regions"]
        self.assertEqual(len(regions), 2)
        self.assertEqual([region["page_ids"] for region in regions], [["page-root"], ["page-about"]])
        self.assertEqual(spec["pages"][0]["components"], [])
        self.assertEqual(spec["information_architecture"]["primary_nav"], [])


class MetadataTests(unittest.TestCase):
    def test_missing_metadata_stays_missing(self):
        spec = build([fx.page(HOME, title=None, lang=None, meta_description=None, canonical=None)])
        page = spec["pages"][0]
        for key in ("title", "language", "meta_description", "canonical_url"):
            self.assertEqual(page[key]["basis"], BASIS_UNKNOWN, key)
            self.assertEqual(page[key]["value"], "", key)
            self.assertFalse(page[key].get("evidence"), key)
        # The site title falls back to the origin, and says so rather than inventing one.
        self.assertEqual(spec["identity"]["title"]["basis"], BASIS_UNKNOWN)
        self.assertEqual(spec["identity"]["title"]["value"], "example.test")
        self.assertTrue(validate_spec(spec).ok)

    def test_page_that_failed_inspection_becomes_a_gap_not_a_page(self):
        spec = build_spec(
            fx.inspection(
                [
                    fx.page(HOME, title="Home", sections=[fx.section("main", heading="h1: Home")]),
                    fx.page(ABOUT, error="navigation timeout after 20000 ms"),
                ],
                skipped=[{"url": "https://example.test/private/", "reason": "robots", "detail": "Disallow: /private/"}],
            )
        )
        self.assertEqual([page["url"] for page in spec["pages"]], [HOME])
        reasons = {(gap["scope"], gap["reason"]) for gap in spec["gaps"]}
        self.assertIn((ABOUT, "page_failed"), reasons)
        self.assertIn(("https://example.test/private/", "robots"), reasons)
        coverage = spec["analysis"]["coverage"]
        self.assertEqual(coverage["pages_failed"], 1)
        self.assertEqual(coverage["pages_skipped"], 1)
        self.assertTrue(validate_spec(spec).ok)

    def test_partial_inspection_is_reported_as_a_warning(self):
        spec = build(
            [fx.page(HOME, title="Home")],
            limits_hit=["pages"],
            max_pages=1,
            skipped=[{"url": "https://example.test/about/", "reason": "page_limit", "detail": "budget"}],
        )
        report = validate_spec(spec)
        self.assertTrue(report.ok)
        self.assertIn("coverage.limited", codes(report))
        self.assertEqual(spec["limits"]["limits_hit"], ["pages"])
        self.assertEqual(spec["analysis"]["coverage"]["limits_hit"], ["pages"])

    def test_a_limit_hit_without_any_gap_is_an_error(self):
        spec = build([fx.page(HOME, title="Home")], limits_hit=["deadline"])
        spec["gaps"] = []
        report = validate_spec(spec)
        self.assertIn("coverage.partial_unrecorded", codes(report))


class IntegrityTests(unittest.TestCase):
    """The builder copies facts; the validator recounts them independently."""

    def test_observed_fact_without_evidence_is_rejected(self):
        spec = build_spec(fx.multi_page_site())
        spec["pages"][0]["title"] = {"value": "Fabricated", "basis": BASIS_OBSERVED}
        report = validate_spec(spec)
        self.assertFalse(report.ok)
        self.assertIn("$.pages[0].title", paths_for(report, "fact.observed_without_evidence"))

    def test_inferred_fact_without_confidence_is_rejected(self):
        spec = build_spec(fx.multi_page_site())
        spec["pages"][0]["layout"] = {"value": "hero -> footer", "basis": BASIS_INFERRED}
        report = validate_spec(spec)
        self.assertIn("$.pages[0].layout", paths_for(report, "fact.inferred_without_confidence"))

    def test_confidence_outside_zero_to_one_is_rejected(self):
        spec = build_spec(fx.multi_page_site())
        spec["pages"][0]["purpose"] = {
            "value": "listing",
            "basis": BASIS_INFERRED,
            "confidence": 1.4,
            "evidence": [{"kind": "page", "ref": HOME, "page": HOME}],
        }
        report = validate_spec(spec)
        self.assertIn("$.pages[0].purpose", paths_for(report, "fact.confidence_range"))

    def test_fabricated_evidence_page_is_rejected(self):
        spec = build_spec(fx.multi_page_site())
        spec["identity"]["title"]["evidence"] = [{"kind": "page", "ref": "https://example.test/", "page": "https://invented.test/"}]
        report = validate_spec(spec)
        self.assertIn("evidence.unknown_page", codes(report))

    def test_unknown_evidence_kind_is_rejected(self):
        spec = build_spec(fx.multi_page_site())
        spec["identity"]["title"]["evidence"] = [{"kind": "vibes", "ref": "html"}]
        report = validate_spec(spec)
        self.assertIn("evidence.unknown_kind", codes(report))

    def test_overstated_provenance_is_rejected(self):
        spec = build_spec(fx.multi_page_site())
        spec["provenance_summary"]["observed_fields"] += 5
        report = validate_spec(spec)
        self.assertIn("$.provenance_summary.observed_fields", paths_for(report, "provenance.inconsistent"))

    def test_evidence_ratio_of_observed_facts_is_one(self):
        spec = build_spec(fx.multi_page_site())
        provenance = spec["provenance_summary"]
        self.assertEqual(provenance["evidence_ratio"], 1.0)
        self.assertEqual(provenance["observed_fields"] + provenance["inferred_fields"] + provenance["unknown_fields"],
                         sum(1 for _ in walk_facts(spec)))

    def test_conflicting_observations_are_recorded_not_resolved_silently(self):
        home = fx.page(
            HOME,
            title="Home",
            sections=[fx.section("main", heading="h1: Home")],
            page_assets=fx.assets(images=[fx.image("https://example.test/logo.png", alt="Company logo")]),
        )
        about = fx.page(
            ABOUT,
            title="About",
            depth=1,
            discovered_on=HOME,
            sections=[fx.section("main", heading="h1: About")],
            page_assets=fx.assets(images=[fx.image("https://example.test/logo.png", alt="", natural=(290, 82))]),
        )
        spec = build_spec(fx.inspection([home, about]))
        conflicts = spec["analysis"]["conflicts"]
        self.assertEqual(len(conflicts), 1)
        conflict = conflicts[0]
        self.assertEqual(conflict["scope"], "asset:https://example.test/logo.png")
        self.assertEqual({item["page_id"] for item in conflict["observations"]}, {"page-about", "page-root"})
        self.assertEqual({item["alt"] for item in conflict["observations"]}, {"Company logo", ""})
        self.assertTrue(validate_spec(spec).ok)

    def test_duplicate_pages_are_reported_not_merged(self):
        twin = dict(fx.page(ABOUT, title="Home", sections=[fx.section("main", heading="h1: Home")]))
        spec = build_spec(
            fx.inspection([fx.page(HOME, title="Home", sections=[fx.section("main", heading="h1: Home")]), twin])
        )
        self.assertEqual(len(spec["pages"]), 2, "distinct URLs must stay distinct pages")
        groups = spec["analysis"]["duplicate_groups"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["page_ids"], ["page-about", "page-root"])
        self.assertEqual(groups[0]["basis"], BASIS_OBSERVED)
        self.assertTrue(validate_spec(spec).ok)

    def test_broken_internal_link_is_a_warning(self):
        spec = build(
            [
                fx.page(
                    HOME,
                    title="Home",
                    nav_regions=[fx.nav_region("header nav", [fx.link("Missing", "https://example.test/missing/")])],
                )
            ]
        )
        report = validate_spec(spec)
        self.assertIn("nav.unresolved_internal_target", codes(report))
        self.assertIn("$.information_architecture.primary_nav[0].target", paths_for(report, "nav.unresolved_internal_target"))

    def test_broken_internal_link_is_silent_when_a_gap_records_it(self):
        spec = build_spec(
            fx.inspection(
                [
                    fx.page(
                        HOME,
                        title="Home",
                        nav_regions=[fx.nav_region("header nav", [fx.link("Missing", "https://example.test/missing/")])],
                    )
                ],
                skipped=[{"url": "https://example.test/missing/", "reason": "robots", "detail": "Disallow"}],
            )
        )
        self.assertNotIn("nav.unresolved_internal_target", codes(validate_spec(spec)))

    def test_file_link_is_not_a_missing_page(self):
        spec = build(
            [
                fx.page(
                    HOME,
                    title="Home",
                    nav_regions=[fx.nav_region("header nav", [fx.link("Download", "https://example.test/docs/manual.pdf")])],
                )
            ]
        )
        self.assertNotIn("nav.unresolved_internal_target", codes(validate_spec(spec)))

    def test_invalid_page_references_are_rejected(self):
        spec = build_spec(fx.multi_page_site())
        spec["components"].append({"id": "nav-ghost", "kind": "navigation", "appears_on": ["page-ghost"]})
        spec["pages"][0]["parent_id"] = "page-ghost"
        spec["information_architecture"]["primary_nav"][0]["resolved"] = True
        spec["information_architecture"]["primary_nav"][0]["target_page_id"] = "page-ghost"
        report = validate_spec(spec)
        found = codes(report)
        self.assertIn("ref.component_page_unknown", found)
        self.assertIn("ref.parent_unknown", found)
        self.assertIn("nav.unknown_page_id", found)

    def test_page_route_must_match_its_url(self):
        spec = build_spec(fx.multi_page_site())
        spec["pages"][0]["route"] = "/not-the-url/"
        report = validate_spec(spec)
        self.assertIn("page.route_mismatch", codes(report))

    def test_duplicate_page_ids_are_rejected(self):
        spec = build_spec(fx.multi_page_site())
        spec["pages"][1]["id"] = spec["pages"][0]["id"]
        report = validate_spec(spec)
        self.assertIn("page.duplicate_id", codes(report))


class DeterminismTests(unittest.TestCase):
    def test_two_builds_of_one_inspection_are_byte_identical(self):
        inspection = fx.multi_page_site()
        first = json.dumps(build_spec(inspection), indent=2, ensure_ascii=False)
        second = json.dumps(build_spec(copy.deepcopy(inspection)), indent=2, ensure_ascii=False)
        self.assertEqual(first, second)

    def test_page_order_in_the_input_does_not_change_the_output(self):
        inspection = fx.multi_page_site()
        shuffled = copy.deepcopy(inspection)
        shuffled["pages"] = list(reversed(shuffled["pages"]))
        self.assertEqual(
            json.dumps(build_spec(inspection), sort_keys=True),
            json.dumps(build_spec(shuffled), sort_keys=True),
        )

    def test_page_ids_depend_on_routes_not_crawl_order(self):
        urls = [DOCS, HOME, ABOUT, "https://example.test/search?q=a", "https://example.test/search?q=b"]
        forward = page_ids(urls)
        backward = page_ids(list(reversed(urls)))
        self.assertEqual(forward, backward)
        self.assertEqual(forward[HOME], "page-root")
        self.assertEqual(len(set(forward.values())), len(urls))

    def test_reconstruction_id_is_stable_and_input_specific(self):
        first = build_spec(fx.multi_page_site())["reconstruction_id"]
        second = build_spec(fx.multi_page_site())["reconstruction_id"]
        other = build_spec(fx.single_page_site())["reconstruction_id"]
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)
        self.assertTrue(first.startswith("rec-"))


class PersistenceTests(unittest.TestCase):
    def test_artifacts_are_written_and_reproducible(self):
        spec = build_spec(fx.multi_page_site(), artifacts=["f22_audit/example/inspection.json"])
        report = validate_spec(spec)
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            paths = write_artifacts(spec, report, first, inspection_path="f22_audit/example/inspection.json")
            write_artifacts(spec, validate_spec(build_spec(fx.multi_page_site())), second,
                            inspection_path="f22_audit/example/inspection.json")
            spec_path, summary_path, validation_path = paths
            for path in paths:
                self.assertTrue(Path(path).exists(), path)
            self.assertEqual(
                Path(spec_path).name, "website_spec.json"
            )
            self.assertEqual(Path(summary_path).name, "website_spec.md")
            self.assertEqual(Path(validation_path).name, "validation.json")
            for name in ("website_spec.json", "website_spec.md", "validation.json"):
                self.assertEqual(
                    (Path(first) / name).read_bytes(),
                    (Path(second) / name).read_bytes(),
                    f"{name} differs between two builds of the same inspection",
                )

    def test_json_artifact_round_trips_through_validation(self):
        spec = build_spec(fx.multi_page_site())
        restored = json.loads(to_json(spec))
        self.assertTrue(validate_spec(restored).ok)
        self.assertEqual(restored["provenance_summary"], spec["provenance_summary"])

    def test_validation_report_is_structured(self):
        spec = build_spec(fx.multi_page_site())
        spec["pages"][0]["title"] = {"value": "Fabricated", "basis": BASIS_OBSERVED}
        payload = validate_spec(spec).to_dict(spec)
        self.assertFalse(payload["ok"])
        self.assertGreaterEqual(payload["error_count"], 1)
        issue = next(item for item in payload["issues"] if item["code"] == "fact.observed_without_evidence")
        self.assertEqual(issue["severity"], "error")
        self.assertEqual(issue["path"], "$.pages[0].title")
        self.assertTrue(issue["message"])

    def test_markdown_summary_cites_the_inspection_and_stays_honest(self):
        spec = build_spec(fx.multi_page_site(), artifacts=["f22_audit/example/inspection.json"])
        markdown = to_markdown(spec, validate_spec(spec), inspection_path="f22_audit/example/inspection.json")
        self.assertIn("f22_audit/example/inspection.json", markdown)
        self.assertIn("inferred", markdown)
        self.assertIn("page-about", markdown)
        # Nothing was invented: every URL in the summary was inspected.
        self.assertNotIn("invented.test", markdown)

    def test_markdown_table_survives_a_title_containing_a_pipe(self):
        spec = build([fx.page(HOME, title="Home | Fixture", sections=[fx.section("main", heading="h1: Home")])])
        markdown = to_markdown(spec, validate_spec(spec))
        row = next(line for line in markdown.splitlines() if line.startswith("| `page-root`"))
        self.assertEqual(row.count(" | "), 7, row)
        self.assertIn("Home \\| Fixture", row)


class BuildErrorTests(unittest.TestCase):
    def test_a_nonexistent_inspection_is_refused(self):
        with self.assertRaises(SpecBuildError):
            build_spec({"pages": []})

    def test_an_inspection_that_never_reached_a_page_is_refused(self):
        inspection = fx.inspection([], entry_url="")
        with self.assertRaises(SpecBuildError):
            build_spec(inspection)

    def test_an_inspection_with_no_inspected_pages_is_refused(self):
        inspection = fx.inspection([fx.page(HOME, error="navigation timeout")])
        with self.assertRaises(SpecBuildError):
            build_spec(inspection)

    def test_a_non_object_inspection_is_refused(self):
        with self.assertRaises(SpecBuildError):
            build_spec([1, 2, 3])

    def test_the_error_names_the_reason(self):
        with self.assertRaises(SpecBuildError) as caught:
            build_spec(fx.inspection([], entry_url=""))
        self.assertEqual(caught.exception.reason, "no_landing_page")


class HostileInputTests(unittest.TestCase):
    """Inspection output is data from the web; odd shapes must not crash the builder."""

    def test_page_without_structure_keys_still_builds(self):
        bare = {"url": HOME, "status": 200, "depth": 0}
        spec = build_spec(fx.inspection([bare]))
        self.assertTrue(validate_spec(spec).ok)
        page = spec["pages"][0]
        self.assertEqual(page["sections"], [])
        self.assertEqual(page["title"]["basis"], BASIS_UNKNOWN)

    def test_unparseable_colour_is_kept_verbatim(self):
        spec = build(
            [
                fx.page(
                    HOME,
                    title="Home",
                    page_styles=fx.styles(palette=[{"value": "var(--brand)", "uses": 3}]),
                )
            ]
        )
        self.assertEqual(spec["design"]["palette_raw"][0]["value"], "var(--brand)")

    def test_style_samples_missing_a_role_are_skipped_not_faked(self):
        spec = build(
            [
                fx.page(
                    HOME,
                    title="Home",
                    page_styles=fx.styles(samples={"body": {"font_size": "16px", "css": "body"}}),
                )
            ]
        )
        roles = [entry["role"] for entry in spec["design"]["type_scale"]]
        self.assertEqual(roles, ["body"])
        self.assertEqual(spec["design"]["type_scale"][0]["weight"], "")


class WriteAffordanceTests(unittest.TestCase):
    """A POST to a JSON API is a write affordance, whatever its noun.

    The authoring-label rule only knew content vocabulary, so an order, booking or
    member form was invisible and its family could never carry fields. That made
    the backend path unreachable for every non-CMS site (B2.4, scenarios C-F).
    """

    def _spec(self, form):
        base = "https://orders.example.test/"
        return build_spec(
            fx.inspection(
                [
                    fx.page(
                        base + "orders/",
                        title="Orders",
                        canonical="/orders/",
                        sections=[fx.section("main .orders", heading="h1: Orders", index=0)],
                        lists=[fx.item_list(css="main ul.orders", item_count=8)],
                    ),
                    fx.page(
                        base + "orders/new/",
                        title="New order",
                        canonical="/orders/new/",
                        depth=1,
                        discovered_on=base + "orders/",
                        sections=[fx.section("main form", heading="h1: New order", index=0)],
                        forms=[form],
                    ),
                ],
                origin="https://orders.example.test",
                requested_url=base,
                entry_url=base,
            )
        )

    def test_a_post_to_a_json_api_carries_the_form_fields(self):
        spec = self._spec(
            fx.form(
                action="/api/orders/",
                method="POST",
                submit_label="Create order",
                controls=[
                    fx.control(name="product", label="Product", required=True),
                    fx.control(name="quantity", type="number", label="Quantity"),
                ],
            )
        )
        order = next(entity for entity in spec["entities"] if entity["name"] == "order")
        self.assertEqual([field["name"] for field in order["fields"]], ["product", "quantity"])
        self.assertTrue(order["write_affordance"]["observed"])

    def test_a_get_search_form_is_not_a_write(self):
        spec = self._spec(
            fx.form(action="/search", method="GET", submit_label="Search", controls=[fx.control(name="q")])
        )
        order = next(entity for entity in spec["entities"] if entity["name"] == "order")
        self.assertEqual(order["fields"], [])
        self.assertFalse(order["write_affordance"]["observed"])

    def test_a_password_post_is_a_sign_in_not_a_write(self):
        spec = self._spec(
            fx.form(
                action="/api/login/",
                method="POST",
                submit_label="Sign in",
                controls=[
                    fx.control(name="username", label="Username"),
                    fx.control(name="password", type="password", label="Password"),
                ],
            )
        )
        order = next(entity for entity in spec["entities"] if entity["name"] == "order")
        self.assertEqual(order["fields"], [])
        self.assertFalse(order["write_affordance"]["observed"])


if __name__ == "__main__":
    unittest.main()
