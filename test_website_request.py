"""Domain-only input must select website reconstruction, not application planning."""

import unittest
from unittest import mock

from core.orchestrator import Orchestrator
from core.website_request import normalize_url, parse_website_request


class NormalizationTests(unittest.TestCase):
    def test_every_common_url_form_normalizes(self):
        for text in (
            "dukadoll.com",
            "www.dukadoll.com",
            "https://dukadoll.com",
            "http://dukadoll.com",
            "https://www.dukadoll.com",
            "dukadoll.com/",
        ):
            with self.subTest(text=text):
                request = parse_website_request(text)
                self.assertIsNotNone(request, text)
                self.assertTrue(request.url.startswith("https://"), request.url)
                self.assertIn("dukadoll.com", request.url)
                self.assertEqual(request.instructions, "")

    def test_http_is_upgraded_to_https(self):
        self.assertEqual(normalize_url("http://example.com/shop"), "https://example.com/shop")

    def test_instructions_are_kept_with_the_reference(self):
        request = parse_website_request(
            "https://example.com, create a similar storefront with a different brand"
        )
        self.assertEqual(request.url, "https://example.com/")
        self.assertEqual(request.instructions, "create a similar storefront with a different brand")

    def test_ordinary_requests_are_not_websites(self):
        for text in (
            "Build a Django REST API for inventory management",
            "Build a task management application",
            "build a shop like dukadoll.com",
            "The domain is dukadoll.com and I want a store",
            "",
        ):
            with self.subTest(text=text):
                self.assertIsNone(parse_website_request(text), text)

    def test_localhost_is_not_a_public_reference(self):
        self.assertIsNone(parse_website_request("localhost:8000"))
        self.assertIsNone(parse_website_request("http://127.0.0.1:8000"))


class OrchestratorRoutingTests(unittest.TestCase):
    def test_domain_only_bypasses_the_generic_planner(self):
        orchestrator = Orchestrator()
        for text in (
            "dukadoll.com",
            "www.dukadoll.com",
            "https://dukadoll.com",
            "http://dukadoll.com",
            "https://www.dukadoll.com",
        ):
            with self.subTest(text=text):
                with mock.patch.object(Orchestrator, "build_website", return_value=True) as website:
                    with mock.patch.object(orchestrator.manager, "plan_project") as planner:
                        self.assertTrue(orchestrator.build_project(text))
                        website.assert_called_once()
                        planner.assert_not_called()
                        self.assertIn("dukadoll.com", website.call_args.args[0].url)

    def test_natural_language_keeps_the_generic_pipeline(self):
        orchestrator = Orchestrator()
        with mock.patch.object(Orchestrator, "build_website") as website:
            with mock.patch.object(orchestrator.manager, "plan_project", side_effect=RuntimeError("provider down")):
                self.assertFalse(orchestrator.build_project("Build a task management application"))
                website.assert_not_called()

    def test_url_plus_instructions_passes_the_instructions_through(self):
        orchestrator = Orchestrator()
        with mock.patch.object(Orchestrator, "build_website", return_value=True) as website:
            text = "https://example.com, create a similar storefront with a different brand"
            self.assertTrue(orchestrator.build_project(text))
            request = website.call_args.args[0]
            self.assertEqual(request.url, "https://example.com/")
            self.assertEqual(request.instructions, "create a similar storefront with a different brand")

    def test_reconstruction_failure_does_not_fall_back_to_crud(self):
        orchestrator = Orchestrator()
        blocked = mock.Mock(
            ok=False,
            console_lines=lambda: [
                "Reconstruction: BLOCKED (blocked.needs_user_input)",
                "Project generation did NOT complete successfully.",
            ],
        )
        with mock.patch("site_pipeline.reconstruct_website", return_value=blocked):
            with mock.patch.object(orchestrator.manager, "plan_project") as planner:
                with mock.patch("builtins.print") as output:
                    self.assertFalse(orchestrator.build_project("dukadoll.com"))
                    planner.assert_not_called()
                    printed = " ".join(str(call.args[0]) for call in output.call_args_list if call.args)
                    self.assertIn("BLOCKED", printed)
                    self.assertIn("did NOT complete successfully", printed)


if __name__ == "__main__":
    unittest.main()
