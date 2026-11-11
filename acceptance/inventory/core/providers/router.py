import os

from core.providers.errors import ProviderError, classify_provider_error
from core.providers.groq_provider import GroqProvider
from core.providers.gemini_provider import GeminiProvider


GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemma-4-26b-a4b-it")


class AIRouter:

    def __init__(self):
        # Groq is fast and currently serves the configured model; Gemini is the
        # fallback. Every agent must have a working pair.
        self.providers = {
            "planner": [GroqProvider(model=GROQ_MODEL), GeminiProvider()],
            "architect": [GroqProvider(model=GROQ_MODEL), GeminiProvider()],
            "backend": [GroqProvider(model=GROQ_MODEL), GeminiProvider()],
            "frontend": [GroqProvider(model=GROQ_MODEL), GeminiProvider()],
            "reviewer": [GroqProvider(model=GROQ_MODEL), GeminiProvider()],
            "fixer": [GroqProvider(model=GROQ_MODEL), GeminiProvider()],
        }

    def chat(self, agent, system_prompt, user_prompt):
        providers = self.providers.get(agent)
        if not providers:
            raise ValueError(f"No AI provider assigned for agent: {agent}")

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
