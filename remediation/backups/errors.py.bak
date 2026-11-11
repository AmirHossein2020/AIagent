def is_permanent_model_error(error) -> bool:
    """Identify provider errors that must not be retried in one generation."""
    message = str(error).lower()
    return getattr(error, "status_code", None) == 404 or "model_not_found" in message or "model not found" in message
