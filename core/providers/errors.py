"""Provider failure taxonomy.

Every provider failure is classified before it leaves the router so the
orchestrator can report the failing stage and category instead of a traceback.
"""


class ProviderError(RuntimeError):
    """One agent could not be served by any provider."""

    def __init__(self, agent, failures):
        self.agent = agent
        self.failures = tuple(failures)
        self.categories = tuple(category for _, category, _ in self.failures)
        detail = "; ".join(
            f"{provider}: {category}: {message}" for provider, category, message in self.failures
        )
        super().__init__(f"All AI providers failed for agent: {agent} ({detail})")

    @property
    def category(self):
        if not self.categories:
            return "unknown"
        return self.categories[-1]


def is_permanent_model_error(error) -> bool:
    """Identify provider errors that must not be retried in one generation."""
    message = str(error).lower()
    return getattr(error, "status_code", None) == 404 or "model_not_found" in message or "model not found" in message


def classify_provider_error(error) -> str:
    """Map a provider exception to a stable category."""
    if isinstance(error, ProviderError):
        return error.category
    status = getattr(error, "status_code", None)
    response = getattr(error, "response", None)
    if status is None and response is not None:
        status = getattr(response, "status_code", None)
    message = str(error).lower()

    if status == 429 or "429" in message or "rate limit" in message or "rate_limit" in message:
        return "rate_limit"
    if status is not None and 500 <= int(status) < 600:
        return "server_error"
    if is_permanent_model_error(error):
        return "invalid_model"
    if isinstance(error, TimeoutError) or "timeout" in message or "timed out" in message:
        return "timeout"
    if status in (401, 403) or "unauthorized" in message or "api key" in message:
        return "auth_error"
    if "empty" in message and "response" in message:
        return "empty_response"
    return "unknown"
