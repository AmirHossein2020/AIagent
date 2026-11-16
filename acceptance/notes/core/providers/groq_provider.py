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
from .errors import is_permanent_model_error


class GroqProvider(BaseProvider):


    name = "Groq"


    def __init__(
        self,
        model = None
    ):

        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY"),
            timeout=120
        )

        # llama-3.1-8b-instant was retired by Groq; the default must be a model
        # the account can actually serve, and GROQ_MODEL overrides it.
        self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")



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

                    # A five-resource plan with explicit field metadata exceeds
                    # 2000 tokens, and even 4096 was cut off mid-JSON. Truncated
                    # JSON is not a schema error the planner can self-correct,
                    # so the budget has to be generous and truncation retried.
                    max_tokens=8192

                )

                choice = response.choices[0]

                if getattr(choice, "finish_reason", None) == "length":

                    print(
                        "Groq response was truncated at max_tokens="
                        f"{8192}; retrying."
                    )

                    continue


                return choice.message.content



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

                # A missing/retired model is permanent for this generation;
                # retrying it only burns time and API quota. Returning empty
                # lets AIRouter move to its configured fallback provider.
                if is_permanent_model_error(e):
                    print(f"Groq model unavailable ({self.model}); using fallback provider.")
                    return ""

                print(
                    "Groq error:",
                    e
                )

                time.sleep(5)



        return ""
