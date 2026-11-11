"""Classified provider failures (defect F5/F6)."""

import unittest

from remediation.tests.support import ROOT

from core.orchestrator import Orchestrator
from core.providers.errors import ProviderError, classify_provider_error
from core.providers.router import AIRouter


class FakeProvider:
    def __init__(self, name, behaviour):
        self.name = name
        self.model = "fake-model"
        self.behaviour = behaviour

    def chat(self, system_prompt, user_prompt):
        if isinstance(self.behaviour, BaseException):
            raise self.behaviour
        return self.behaviour


class StatusError(Exception):
    def __init__(self, message, status_code):
        super().__init__(message)
        self.status_code = status_code


class RouterClassificationTests(unittest.TestCase):
    def _router(self, *providers):
        router = AIRouter.__new__(AIRouter)
        router.providers = {"planner": list(providers)}
        return router

    def test_timeout_falls_over_and_is_classified(self):
        router = self._router(
            FakeProvider("primary", TimeoutError("request timed out")),
            FakeProvider("backup", "ok"),
        )
        self.assertEqual(router.chat("planner", "", ""), "ok")

    def test_every_failure_becomes_a_classified_error(self):
        cases = {
            "timeout": TimeoutError("timed out"),
            "rate_limit": StatusError("429 Too Many Requests", 429),
            "server_error": StatusError("500 Internal", 500),
            "invalid_model": StatusError("model_not_found: gpt-x", 404),
            "auth_error": StatusError("401 Unauthorized", 401),
        }
        for expected, error in cases.items():
            router = self._router(FakeProvider("primary", error), FakeProvider("backup", error))
            with self.assertRaises(ProviderError) as caught:
                router.chat("planner", "", "")
            self.assertEqual(caught.exception.category, expected, expected)
            self.assertIn("All AI providers failed for agent: planner", str(caught.exception))

    def test_empty_response_is_classified(self):
        router = self._router(FakeProvider("primary", "   "))
        with self.assertRaises(ProviderError) as caught:
            router.chat("planner", "", "")
        self.assertEqual(caught.exception.category, "empty_response")

    def test_classifier_maps_common_errors(self):
        self.assertEqual(classify_provider_error(TimeoutError("x")), "timeout")
        self.assertEqual(classify_provider_error(StatusError("500", 500)), "server_error")
        self.assertEqual(classify_provider_error(StatusError("429", 429)), "rate_limit")
        self.assertEqual(classify_provider_error(Exception("weird")), "unknown")


class OrchestratorFailureTests(unittest.TestCase):
    def test_planner_provider_outage_returns_false_instead_of_raising(self):
        orchestrator = Orchestrator()
        orchestrator.manager = type(
            "Boom", (), {"plan_project": lambda self, _: (_ for _ in ()).throw(
                ProviderError("planner", [("groq", "server_error", "500")])
            )}
        )()
        self.assertFalse(orchestrator.build_project("Create a notes app"))

    def test_architect_provider_outage_returns_false_instead_of_raising(self):
        orchestrator = Orchestrator()
        plan = {
            "project_name": "Notes",
            "resources": [{"name": "note", "fields": [{"name": "title", "type": "str"}]}],
            "project_type": "full_stack",
            "description": "Create a notes app",
            "backend_tasks": [],
            "frontend_tasks": [],
        }
        orchestrator.manager = type("Ok", (), {"plan_project": lambda self, _: plan})()
        orchestrator.architecture = type(
            "Boom", (), {"design": lambda self, _: (_ for _ in ()).throw(RuntimeError("All AI providers failed"))}
        )()
        self.assertFalse(orchestrator.build_project("Create a notes app"))

    def test_failure_is_reported_with_stage_and_category(self):
        orchestrator = Orchestrator()
        error = ProviderError("planner", [("groq", "rate_limit", "429")])
        self.assertFalse(orchestrator._stage_failed("planner", error))

    def test_router_no_longer_raises_bare_runtime_error(self):
        source = (ROOT / "core" / "providers" / "router.py").read_text(encoding="utf-8")
        self.assertNotIn("raise RuntimeError(f\"All AI providers failed", source)
        self.assertIn("raise ProviderError(agent, failures)", source)


if __name__ == "__main__":
    unittest.main()
