"""Deterministic provider for explicit offline and test runs.

``FakeProvider`` is never selected implicitly. ``AIRouter`` builds one only
when it is asked to (``AIRouter(offline=True)``), which the CLI and tests
request through ``AIAGENT_OFFLINE=1`` or by injecting a router directly.

A fake answer is a test double, not model output: when a prompt has no
configured answer this provider raises instead of inventing content, so an
offline run can never report a model-authored success it did not have.
"""

import ast
import json

from .base import BaseProvider

OFFLINE_ENV = "AIAGENT_OFFLINE"

PLANNER_MARKER = "You are the Project Manager"
ARCHITECT_MARKER = "You are an architecture agent"

_TRUE = {"1", "true", "yes", "on"}


class FakeProviderError(RuntimeError):
    """A fake prompt with no deterministic answer was requested."""


class FakeProvider(BaseProvider):
    """Answer prompts from a fixed, ordered mapping of marker to response.

    ``responses`` is an ordered mapping whose keys are substrings of the
    combined system/user prompt. The first marker found wins. A callable value
    is invoked with ``(system_prompt, user_prompt)`` so a test can derive its
    answer from the prompt without a model. ``default`` is used when no marker
    matches; leaving it unset makes an unmatched prompt an error.
    """

    name = "Fake"

    def __init__(self, responses=None, default=None, model="deterministic"):
        self.model = model
        self.responses = dict(responses or {})
        self.default = default
        self.calls = []

    def chat(self, system_prompt, user_prompt):
        self.calls.append((system_prompt, user_prompt))
        prompt = f"{system_prompt or ''}\n{user_prompt or ''}"
        for marker, response in self.responses.items():
            if marker.lower() in prompt.lower():
                if callable(response):
                    return response(system_prompt, user_prompt)
                return response
        if callable(self.default):
            return self.default(system_prompt, user_prompt)
        if self.default is not None:
            return self.default
        raise FakeProviderError(
            "FakeProvider has no deterministic answer for this prompt. "
            "Configure a response instead of asking a fake model to invent code."
        )


def _plan_from_prompt(user_prompt):
    """Read the planner contract the architecture prompt embeds."""
    text = user_prompt or ""
    start = text.find("Planner contract (immutable): ")
    if start == -1:
        raise FakeProviderError("The architecture prompt did not embed a planner contract.")
    start += len("Planner contract (immutable): ")
    end = text.find("\n\nPlanned resources", start)
    literal = text[start:end if end != -1 else None].strip()
    return ast.literal_eval(literal)


def _offline_plan(_system_prompt, user_prompt):
    """A plan with no resource contract, so the domain is inferred.

    Nothing here invents a model decision: the request itself still determines
    the project type and resource, and the run is reported as PARTIAL.
    """
    request = (user_prompt or "").strip().splitlines()
    return json.dumps(
        {
            "project_name": "Offline Project",
            "project_type": "frontend_only",
            "description": request[0] if request else "",
            "resources": [],
            "backend_tasks": [],
            "frontend_tasks": [],
        }
    )


def _offline_architecture(_system_prompt, user_prompt):
    """The deterministic minimal architecture for the embedded plan."""
    from core.project_contract import minimal_architecture

    return json.dumps(minimal_architecture(_plan_from_prompt(user_prompt)))


def offline_provider():
    """Return the provider used when offline mode is explicitly enabled."""
    return FakeProvider(
        {
            PLANNER_MARKER: _offline_plan,
            ARCHITECT_MARKER: _offline_architecture,
        }
    )


__all__ = [
    "FakeProvider",
    "FakeProviderError",
    "OFFLINE_ENV",
    "offline_provider",
]
