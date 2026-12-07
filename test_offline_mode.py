"""Offline mode: providers, dependency injection and a fake-provider build.

Every test here runs without Groq or Gemini credentials. The generated-project
test is the only slow one: it drives the real pipeline with the deterministic
FakeProvider, then builds the generated React app and migrates the generated
Django backend for real.
"""

import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from agents.architecture import ArchitectureAgent
from agents.manager import ManagerAgent
from core.ai_client import AIClient
from core.orchestrator import Orchestrator
from core.project_contract import minimal_architecture
from core.project_workspace import ProjectWorkspace
from core.providers.errors import ProviderError
from core.providers.fake_provider import (
    FakeProvider,
    FakeProviderError,
    offline_provider,
)
from core.providers.router import AIRouter

HAS_NPM = shutil.which("npm") is not None
HAS_DJANGO = importlib.util.find_spec("django") is not None

NO_KEYS = {"GROQ_API_KEY": "", "GEMINI_API_KEY": "", "AIAGENT_OFFLINE": ""}


class RouterDependencyInjectionTests(unittest.TestCase):
    def test_an_injected_chain_is_used_in_order(self):
        first = FakeProvider(default="")
        second = FakeProvider(default='{"answer": true}')
        router = AIRouter(providers={"planner": [first, second]})
        self.assertEqual(router.chat("planner", "system", "user"), '{"answer": true}')
        self.assertEqual(len(first.calls), 1)
        self.assertEqual(len(second.calls), 1)

    def test_agents_without_a_provider_are_rejected_explicitly(self):
        router = AIRouter(providers={"planner": [FakeProvider(default="")]})
        with self.assertRaises(ProviderError):
            router.chat("backend", "system", "user")

    def test_missing_keys_construct_no_real_provider(self):
        with mock.patch.dict(os.environ, NO_KEYS, clear=False):
            with mock.patch("core.providers.router.GroqProvider") as groq:
                with mock.patch("core.providers.router.GeminiProvider") as gemini:
                    router = AIRouter()
        groq.assert_not_called()
        gemini.assert_not_called()
        self.assertTrue(all(chain == [] for chain in router.providers.values()))

    def test_missing_keys_raise_a_typed_configuration_error(self):
        with mock.patch.dict(os.environ, NO_KEYS, clear=False):
            router = AIRouter()
        with self.assertRaises(ProviderError) as raised:
            router.chat("planner", "system", "user")
        self.assertEqual(raised.exception.category, "not_configured")

    def test_configured_keys_keep_groq_then_gemini_fallback(self):
        groq = SimpleNamespace(name="Groq", model="g", chat=lambda *args: "")
        gemini = SimpleNamespace(name="Gemini", model="m", chat=lambda *args: "gemini answer")
        with mock.patch.dict(
            os.environ,
            {"GROQ_API_KEY": "test", "GEMINI_API_KEY": "test", "AIAGENT_OFFLINE": ""},
            clear=False,
        ):
            with mock.patch("core.providers.router.GroqProvider", return_value=groq) as groq_cls:
                with mock.patch("core.providers.router.GeminiProvider", return_value=gemini):
                    router = AIRouter()
        groq_cls.assert_called_once()
        self.assertEqual([item.name for item in router.providers["fixer"]], ["Groq", "Gemini"])
        self.assertEqual(router.chat("fixer", "system", "user"), "gemini answer")

    def test_gemini_alone_is_a_valid_chain(self):
        gemini = SimpleNamespace(name="Gemini", model="m", chat=lambda *args: "only gemini")
        with mock.patch.dict(
            os.environ,
            {"GROQ_API_KEY": "", "GEMINI_API_KEY": "test", "AIAGENT_OFFLINE": ""},
            clear=False,
        ):
            with mock.patch("core.providers.router.GeminiProvider", return_value=gemini):
                router = AIRouter()
        self.assertEqual([item.name for item in router.providers["planner"]], ["Gemini"])

    def test_general_agent_imports_without_a_key(self):
        # Importing a module must not require credentials; only a call does.
        with mock.patch.dict(os.environ, NO_KEYS, clear=False):
            module = importlib.import_module("agents.general_agent")
        self.assertTrue(callable(module.ask_agent))

    def test_ai_client_accepts_an_injected_router(self):
        router = AIRouter(providers={"planner": [FakeProvider(default="injected")]})
        self.assertEqual(AIClient(router=router).chat("s", "u", agent="planner"), "injected")


class OfflineModeTests(unittest.TestCase):
    def test_offline_mode_never_builds_a_real_provider(self):
        with mock.patch.dict(
            os.environ,
            {"GROQ_API_KEY": "test", "GEMINI_API_KEY": "test", "AIAGENT_OFFLINE": "1"},
            clear=False,
        ):
            with mock.patch("core.providers.router.GroqProvider") as groq:
                with mock.patch("core.providers.router.GeminiProvider") as gemini:
                    router = AIRouter()
        groq.assert_not_called()
        gemini.assert_not_called()
        for agent in ("planner", "architect", "backend", "frontend", "reviewer", "fixer"):
            self.assertEqual([item.name for item in router.providers[agent]], ["Fake"])

    def test_offline_planner_produces_a_valid_plan(self):
        ai = AIClient(router=AIRouter(offline=True))
        plan = ManagerAgent(ai=ai).plan_project(
            "Inventory management with a full stack Django and React application"
        )
        self.assertEqual(plan["project_type"], "full_stack")
        self.assertEqual(plan["resource"], "inventory")
        # No resource contract was invented: the domain is inferred, so the run
        # is honestly reported as PARTIAL.
        self.assertFalse(plan["domain_planned"])

    def test_offline_architecture_matches_the_plan(self):
        ai = AIClient(router=AIRouter(offline=True))
        plan = ManagerAgent(ai=ai).plan_project(
            "Inventory management with a full stack Django and React application"
        )
        architecture = ArchitectureAgent(ai=ai).design(plan)
        expected = minimal_architecture(plan)
        self.assertEqual(json.loads(json.dumps(architecture)), expected)
        self.assertIn(plan["resource"], architecture["backend_apps"])

    def test_fake_provider_refuses_to_invent_an_answer(self):
        with self.assertRaises(FakeProviderError):
            FakeProvider().chat("unknown system prompt", "unknown user prompt")

    def test_fake_provider_is_deterministic(self):
        system = "You are the Project Manager of an AI Software Development Team."
        first = offline_provider().chat(system, "Build a notes app")
        second = offline_provider().chat(system, "Build a notes app")
        self.assertEqual(first, second)
        self.assertEqual(json.loads(first)["resources"], [])

    def test_orchestrator_is_constructible_without_credentials(self):
        with mock.patch.dict(os.environ, NO_KEYS, clear=False):
            orchestrator = Orchestrator()
        self.assertIsNotNone(orchestrator.manager)
        self.assertIsNotNone(orchestrator.architecture)
        self.assertEqual(orchestrator.manager.ai.router.providers["planner"], [])

    def test_orchestrator_propagates_an_injected_client(self):
        ai = AIClient(router=AIRouter(offline=True))
        orchestrator = Orchestrator(ai=ai)
        self.assertIs(orchestrator.manager.ai, ai)
        self.assertIs(orchestrator.architecture.ai, ai)
        self.assertIs(orchestrator.fixer.ai, ai)
        self.assertIs(orchestrator.backend_generator.ai, ai)
        self.assertIs(orchestrator.frontend_generator.ai, ai)


@unittest.skipUnless(HAS_NPM, "npm is required to build the generated frontend")
@unittest.skipUnless(HAS_DJANGO, "Django is required to migrate the generated backend")
class FakeProviderGeneratedProjectTests(unittest.TestCase):
    """The real React build and Django migration/HTTP runtime, without keys."""

    def test_generated_project_builds_and_migrates_offline(self):
        ai = AIClient(router=AIRouter(offline=True))
        with tempfile.TemporaryDirectory(prefix="offline-build-") as directory:
            orchestrator = Orchestrator(ai=ai)
            with mock.patch(
                "core.orchestrator.ProjectWorkspace",
                lambda name: ProjectWorkspace(name, base=directory),
            ):
                ok = orchestrator.build_project(
                    "Inventory management with a full stack Django and React application"
                )

            # build_project only returns True after static validation, the real
            # frontend build and the runtime integration smoke test passed.
            self.assertTrue(ok, "offline generation did not complete successfully")

            root = Path(directory) / "Offline Project"
            self.assertTrue((root / "frontend/dist/index.html").is_file())
            self.assertTrue((root / "frontend/node_modules").is_dir())

            environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
            for args in (["check"], ["migrate", "--noinput"]):
                completed = subprocess.run(
                    [sys.executable, "manage.py", *args],
                    cwd=root / "backend",
                    capture_output=True,
                    text=True,
                    timeout=300,
                    env=environment,
                )
                self.assertEqual(
                    completed.returncode,
                    0,
                    f"manage.py {' '.join(args)} failed:\n"
                    f"{completed.stdout[-3000:]}{completed.stderr[-3000:]}",
                )


if __name__ == "__main__":
    unittest.main()
