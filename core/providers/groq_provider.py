import os
import time
from dotenv import load_dotenv

load_dotenv()

from groq import (
    Groq,
    RateLimitError,
    APITimeoutError,
    APIConnectionError
)

from .base import BaseProvider


class GroqProvider(BaseProvider):


    name = "Groq"


    def __init__(
        self,
        model = "llama-3.3-70b-versatile"
    ):

        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY"),
            timeout=120
        )


        self.model = model



    def chat(
        self,
        system_prompt,
        user_prompt
    ):


        for attempt in range(3):

            try:

                response = self.client.chat.completions.create(

                    model=self.model,

                    messages=[

                        {
                            "role": "system",
                            "content": system_prompt
                        },

                        {
                            "role": "user",
                            "content": user_prompt
                        }

                    ],

                    temperature=0.1,

                    max_tokens=2000

                )


                return response.choices[0].message.content



            except RateLimitError as e:

                print("Groq quota exceeded, switching provider...")

                return ""



            except (
                APITimeoutError,
                APIConnectionError
            ) as e:

                print(
                    "Groq connection error:",
                    e
                )

                time.sleep(5)



            except Exception as e:

                print(
                    "Groq error:",
                    e
                )

                time.sleep(5)



        return ""
