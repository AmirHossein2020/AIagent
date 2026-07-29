from groq import Groq
from config import GROQ_API_KEY


class AIClient:

    def __init__(self):
        self.client = Groq(api_key=GROQ_API_KEY)

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = "llama-3.1-8b-instant"
    ):

        response = self.client.chat.completions.create(
            model=model,
            temperature=0.1,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
        )

        return response.choices[0].message.content.strip()