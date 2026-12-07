from groq import Groq
from config import require_groq_api_key


def ask_agent(prompt: str):

    # The client is built on first use so importing this module does not
    # require credentials; only a real AI call does.
    client = Groq(
        api_key=require_groq_api_key()
    )

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response.choices[0].message.content