"""Regression tests for the website-inspired generator (Phases 6 and 7).

Phase 6 proved three categories: a bookstore, a marketing site and a
community/membership platform. Phase 7 adds an editorial reference and a
technical documentation reference, plus structural classification signals
that keep a dated publication from being read as a storefront or a manual.
"""

import functools
import json
import unittest
from pathlib import Path

from website_inspired import build_brief, classify, frontend_files, route_map, validate_brief
from website_inspired.brief import SECTION_KINDS

ROOT = Path(__file__).resolve().parent

PLANS = {
    "marketing": ROOT / "f22_audit/python.org/plan/website_plan.json",
    "ecommerce": ROOT / "f23_audit/books.toscrape.com/plan/website_plan.json",
    "editorial": ROOT / "f23_audit/blog.python.org/website_plan.json",
    "documentation": ROOT / "f23_audit/docs.python.org/tutorial/website_plan.json",
}

ARTIFACTS = {
    "marketing": ROOT / "f23_audit/python.org",
    "ecommerce": ROOT / "f23_audit/books.toscrape.com",
    "editorial": ROOT / "f23_audit/blog.python.org",
    "documentation": ROOT / "f23_audit/docs.python.org/tutorial",
}

EXPECTED_CATEGORY = {
    "marketing": "marketing",
    "ecommerce": "ecommerce",
    "editorial": "editorial",
    "documentation": "documentation",
}


@functools.lru_cache(maxsize=None)
def plan(name):
    path = PLANS[name]
    if not path.exists():  # pragma: no cover - evidence is committed
        raise unittest.SkipTest(f"{path} is not present")
    return json.loads(path.read_text(encoding="utf-8"))


def reference_url(plan_data):
    return (plan_data.get("reference") or {}).get("url") or (plan_data.get("source") or {}).get("url", "")


@functools.lru_cache(maxsize=None)
def brief(name):
    return build_brief(plan(name))


def pages(brief_data):
    return brief_data["site"]["pages"]


class ClassificationTests(unittest.TestCase):
    def test_each_reference_gets_its_structural_category(self):
        for name, expected in EXPECTED_CATEGORY.items():
            with self.subTest(name=name):
                result = classify(plan(name))
                self.assertEqual(result["value"], expected, result["scores"])
                self.assertTrue(result["explanation"])

    def test_classification_scores_are_explainable(self):
        result = classify(plan("editorial"))
        self.assertIn("signals", result)
        self.assertIn("scores", result)
        for signal in result["signals"]:
            self.assertIn("signal", signal)
            self.assertIn("weight", signal)
            self.assertIn("basis", signal)

    def test_dated_publication_is_not_treated_as_a_shop(self):
        result = classify(plan("editorial"))
        self.assertEqual(result["value"], "editorial")
        self.assertGreater(result["scores"]["editorial"], result["scores"]["ecommerce"])
        self.assertIn(
            "articles are published at dated routes",
            [signal["signal"] for signal in result["signals"]],
        )

    def test_documentation_tree_is_recognised_structurally(self):
        result = classify(plan("documentation"))
        self.assertEqual(result["value"], "documentation")
        self.assertIn(
            "a nested route family shares one section prefix",
            [signal["signal"] for signal in result["signals"]],
        )


class BriefContractTests(unittest.TestCase):
    def test_every_brief_has_a_complete_site(self):
        for name in PLANS:
            with self.subTest(name=name):
                data = brief(name)
                site = data["site"]
                self.assertTrue(data["brand"]["name"])
                self.assertTrue(data["brand"]["tagline"])
                self.assertTrue(site["title"])
                self.assertTrue(site["pages"])
                self.assertTrue(site["nav"])
                self.assertTrue(data["design"]["palette"]["accent"])
                routes = {page["route"] for page in site["pages"]}
                self.assertEqual(len(routes), len(site["pages"]), "routes are unique")
                for page in site["pages"]:
                    self.assertTrue(page["id"])
                    self.assertTrue(page["title"])
                    self.assertTrue(page["sections"])
                    for section in page["sections"]:
                        self.assertIn(section["kind"], SECTION_KINDS, (name, page["id"]))
                for item in site["nav"]:
                    self.assertIn(item["route"], routes, (name, item))

    def test_briefs_validate_against_their_plan(self):
        for name in PLANS:
            with self.subTest(name=name):
                data = brief(name)
                self.assertEqual(validate_brief(data, plan(name)), [])

class CatalogTests(unittest.TestCase):
    def test_storefront_keeps_product_detail_pages(self):
        data = brief("ecommerce")
        catalogue = next(page for page in pages(data) if page["id"] == "catalogue")
        products = next(section for section in catalogue["sections"] if section["kind"] == "products")
        self.assertGreaterEqual(len(products["items"]), 3)
        self.assertTrue(products["items"][0]["name"])

    def test_marketing_keeps_sections_and_calls_to_action(self):
        data = brief("marketing")
        kinds = {section["kind"] for page in pages(data) for section in page["sections"]}
        self.assertIn("hero", kinds)
        self.assertIn("features", kinds)
        self.assertNotIn("products", kinds)


class EditorialExperienceTests(unittest.TestCase):
    def test_articles_are_full_pages_with_labelled_metadata(self):
        data = brief("editorial")
        articles = [page for page in pages(data) if page["id"].startswith("article-")]
        self.assertGreaterEqual(len(articles), 3)
        for page in articles:
            section = page["sections"][0]
            self.assertEqual(section["kind"], "article")
            self.assertTrue(section["author"])
            self.assertTrue(section["published"])
            self.assertTrue(section["sample_note"])
            self.assertGreaterEqual(len(section["blocks"]), 5)
            self.assertTrue(section["related"])

    def test_listing_links_to_stories_and_reports_reading_time(self):
        data = brief("editorial")
        listing = next(page for page in pages(data) if page["id"] == "stories")
        section = next(item for item in listing["sections"] if item["kind"] == "articles")
        routes = {page["route"] for page in pages(data)}
        self.assertTrue(section["items"])
        for item in section["items"]:
            self.assertIn(item["route"], routes)
            self.assertIn("min read", item["meta"])

    def test_topics_have_real_category_pages(self):
        data = brief("editorial")
        topics = next(page for page in pages(data) if page["id"] == "topics")
        cards = next(item for item in topics["sections"] if item["kind"] == "topics")["items"]
        routes = {page["route"] for page in pages(data)}
        self.assertTrue(cards)
        for card in cards:
            self.assertIn(card["route"], routes)

    def test_editorial_is_not_a_storefront_or_admin_surface(self):
        kinds = {section["kind"] for page in pages(brief("editorial")) for section in page["sections"]}
        self.assertIn("article", kinds)
        self.assertIn("topics", kinds)
        self.assertNotIn("products", kinds)
        self.assertNotIn("modules", kinds)


class DocumentationExperienceTests(unittest.TestCase):
    def test_docs_pages_share_the_docs_layout(self):
        data = brief("documentation")
        docs = [page for page in pages(data) if page.get("layout") == "docs"]
        self.assertGreaterEqual(len(docs), 4)
        for page in docs:
            self.assertTrue(page["route"].startswith(("/docs/", "/changelog/")))

    def test_sidebar_is_nested_and_every_entry_resolves(self):
        data = brief("documentation")
        nav = data["site"]["docs_nav"]
        self.assertGreaterEqual(len(nav), 3)
        routes = {page["route"] for page in pages(data)}
        for group in nav:
            self.assertTrue(group["items"])
            for item in group["items"]:
                self.assertIn(item["route"], routes)

    def test_docs_include_code_and_previous_next(self):
        kinds = {section["kind"] for page in pages(brief("documentation")) for section in page["sections"]}
        self.assertIn("code", kinds)
        self.assertIn("pager", kinds)

    def test_docs_are_not_an_ecommerce_surface(self):
        kinds = {section["kind"] for page in pages(brief("documentation")) for section in page["sections"]}
        self.assertIn("article", kinds)
        self.assertNotIn("products", kinds)


class FrontendTests(unittest.TestCase):
    def test_generated_frontend_covers_every_route(self):
        for name in PLANS:
            with self.subTest(name=name):
                data = brief(name)
                files = frontend_files(data)
                mapping = route_map(data)
                self.assertEqual(mapping, {page["route"]: page["id"] for page in pages(data)})
                self.assertIn("frontend/src/main.jsx", files)
                self.assertIn("frontend/src/App.css", files)

    def test_phase_seven_components_and_hooks_are_present(self):
        editorial = frontend_files(brief("editorial"))
        docs = frontend_files(brief("documentation"))
        self.assertIn("data-story-link", editorial["frontend/src/components/Articles.jsx"])
        self.assertIn("data-copy-code", editorial["frontend/src/components/CodeBlock.jsx"])
        self.assertIn("sidebar", docs["frontend/src/components/DocsNav.jsx"])
        self.assertIn("data-copy-code", docs["frontend/src/components/CodeBlock.jsx"])

    def test_no_generated_frontend_embeds_the_reference(self):
        for name in PLANS:
            data = brief(name)
            host = reference_url(plan(name)).split("//")[1].split("/")[0]
            for path, source in frontend_files(data).items():
                self.assertNotIn(f'src="https://{host}', source, (name, path))
                self.assertNotIn("<iframe", source, (name, path))


class EvidenceTests(unittest.TestCase):
    def test_dukadoll_is_a_storefront_not_documentation(self):
        path = ROOT / "f23_audit/dukadoll.com/website_plan.json"
        if not path.exists():  # pragma: no cover
            self.skipTest("the dukadoll inspection is not present")
        plan = json.loads(path.read_text(encoding="utf-8"))
        result = classify(plan)
        self.assertEqual(result["value"], "ecommerce")
        self.assertGreater(result["scores"]["ecommerce"], result["scores"]["documentation"])
        data = build_brief(plan)
        self.assertEqual(data["category"]["value"], "ecommerce")
        self.assertNotIn(data["brand"]["name"], {"Paper & Pine", "Foxglove Books", "The Lantern Shelf"})
        pages = data["site"]["pages"]
        routes = {page["route"] for page in pages}
        self.assertTrue(any(section["kind"] == "product" for page in pages for section in page["sections"]))
        self.assertTrue(any(section["kind"] == "collections" for page in pages for section in page["sections"]))
        for page in pages:
            for section in page["sections"]:
                if section["kind"] == "product":
                    self.assertIn(section["product"]["route"], routes)
        self.assertLessEqual(len(data["site"]["nav"]), 5)

    def test_saved_verification_reports_all_pass(self):
        for name, directory in ARTIFACTS.items():
            path = directory / "verification.json"
            if not path.exists():  # pragma: no cover
                self.skipTest(f"{path} is not present")
            report = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(name=name):
                self.assertTrue(report["ok"])
                self.assertGreaterEqual(len(report["checks"]), 30)
                self.assertEqual([c for c in report["checks"] if c["status"] == "failed"], [])

    def test_phase_seven_counts_cover_desktop_and_mobile(self):
        for name, directory in {"editorial": ARTIFACTS["editorial"], "documentation": ARTIFACTS["documentation"]}.items():
            report = json.loads((directory / "verification.json").read_text(encoding="utf-8"))
            labels = " ".join(check.get("label") or check.get("name") or "" for check in report["checks"]).lower()
            self.assertIn("mobile", labels, name)
            self.assertIn("desktop", labels, name)


if __name__ == "__main__":
    unittest.main()
