import os
from dotenv import load_dotenv

load_dotenv()

# Importing this module must not require credentials: the orchestrator, the
# deterministic templates and every non-AI code path have to be constructible
# without keys. Provider selection checks these values itself and reports a
# missing configuration instead of failing at import time.
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


def require_groq_api_key():
    """Raise the historical error only for callers that truly need a key."""
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY was not found")
    return GROQ_API_KEY
