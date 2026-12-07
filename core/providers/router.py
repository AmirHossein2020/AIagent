import os

from dotenv import load_dotenv

from core.providers.errors import ProviderError, classify_provider_error
from core.providers.fake_provider import OFFLINE_ENV, offline_provider
from core.providers.groq_provider import GroqProvider
from core.providers.gemini_provider import GeminiProvider

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemma-4-26b-a4b-it")

AGENTS = ("planner", "architect", "backend", "frontend", "reviewer", "fixer")

_TRUE = {"1", "true", "yes", "on"}

_WARNED_NO_PROVIDER = False


def offline_mode_enabled(explicit=None):
    """Whether the explicit fake/offline configuration was requested."""
    if explicit is not None:
        return bool(explicit)
    return os.getenv(OFFLINE_ENV, "").strip().lower() in _TRUE


class AIRouter:

    def __init__(self, providers=None, offline=None):
        # Dependency injection for tests: an agent maps to its provider chain.
        if providers is not None:
            if isinstance(providers, dict):
                self.providers = {
                    agent: self._chain(providers.get(agent)) for agent in AGENTS
                }
            else:
                chain = self._chain(providers)
                self.providers = {agent: list(chain) for agent in AGENTS}
            return

        # Offline mode is opt-in and wins over configured keys: it is an
        # explicit test/diagnostic switch, never a silent production fallback.
        if offline_mode_enabled(offline):
            fake = offline_provider()
            print("AI offline mode: using the deterministic FakeProvider.")
            self.providers = {agent: [fake] for agent in AGENTS}
            return

        # A provider is constructed only when its key exists; constructing
        # Groq/Gemini with a missing key raises, so absence is checked first.
        chain = []
        if os.getenv("GROQ_API_KEY"):
            chain.append(GroqProvider(model=GROQ_MODEL))
        if os.getenv("GEMINI_API_KEY"):
            chain.append(GeminiProvider())
        if not chain:
            global _WARNED_NO_PROVIDER
            if not _WARNED_NO_PROVIDER:
                _WARNED_NO_PROVIDER = True
                print(
                    "No AI provider configured: set GROQ_API_KEY or GEMINI_API_KEY, "
                    f"or set {OFFLINE_ENV}=1 for deterministic offline runs."
                )
        # Groq is fast and currently serves the configured model; Gemini is the
        # fallback. Every agent shares the same configured chain.
        self.providers = {agent: list(chain) for agent in AGENTS}

    @staticmethod
    def _chain(providers):
        if providers is None:
            return []
        if isinstance(providers, (list, tuple)):
            return list(providers)
        return [providers]

    def chat(self, agent, system_prompt, user_prompt):
        providers = self.providers.get(agent)
        if not providers:
            raise ProviderError(
                agent,
                [
                    (
                        "config",
                        "not_configured",
                        "no AI provider for this agent; set GROQ_API_KEY or "
                        f"GEMINI_API_KEY, or set {OFFLINE_ENV}=1",
                    )
                ],
            )

        failures = []
        for provider in providers:
            try:
                print(f"{agent} using {provider.name} ({getattr(provider, 'model', 'unknown')})")
                result = provider.chat(system_prompt, user_prompt)
            except Exception as error:  # noqa: BLE001 - reported, not hidden
                category = classify_provider_error(error)
                failures.append((provider.name, category, f"{type(error).__name__}: {error}"))
                print(f"{provider.name} failed [{category}]: {error}")
                continue
            if result and str(result).strip():
                print(f"{provider.name} success")
                return result
            failures.append((provider.name, "empty_response", "returned an empty response"))
            print(f"{provider.name} returned empty")

        raise ProviderError(agent, failures)
