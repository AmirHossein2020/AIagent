import os

from google import genai
from dotenv import load_dotenv

from .base import BaseProvider

load_dotenv()


class GeminiProvider(BaseProvider):

    name = "Gemini"

    def __init__(
        self,
        model=None
    ):

        self.client = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY")
        )

        # Configurable so a retired model never becomes a silent outage.
        self.model = model or os.getenv("GEMINI_MODEL", "gemma-4-26b-a4b-it")

    def chat(
        self,
        system_prompt,
        user_prompt,
        **kwargs
    ) -> str:

        prompt = f"""
{system_prompt}

-------------------------

{user_prompt}
"""

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
        )

        if hasattr(response, "text") and response.text:
            return response.text

        return ""