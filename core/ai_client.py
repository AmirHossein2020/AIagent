import os
import json
import re
import time

from groq import Groq, RateLimitError, APITimeoutError, APIConnectionError
from dotenv import load_dotenv


load_dotenv()


class AIClient:


    def __init__(self):

        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY"),
            timeout=120.0
        )


        # Fast model
        self.model = "llama-3.1-8b-instant"



    def chat(
        self,
        system_prompt,
        user_prompt
    ):


        max_retries = 3


        for attempt in range(max_retries):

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


                    max_tokens=4000,


                    timeout=120

                )


                return response.choices[0].message.content



            except RateLimitError:


                wait = 60


                print(
                    f"Groq rate limit. Waiting {wait}s..."
                )


                time.sleep(wait)



            except (
                APITimeoutError,
                APIConnectionError
            ) as e:


                print(
                    f"Groq connection error {attempt+1}/{max_retries}:",
                    e
                )


                time.sleep(5)



            except Exception as e:


                print(
                    "AI Error:",
                    e
                )


                time.sleep(5)




        print(
            "AI request failed after retries"
        )


        return ""




    def parse_json(
        self,
        response
    ):


        if not response:

            return {}



        response = (
            response
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )



        # Find JSON object or array

        start_object = response.find("{")
        start_array = response.find("[")



        if start_object == -1 and start_array == -1:

            raise Exception(
                "No JSON found"
            )



        if (
            start_array != -1 and
            (
                start_object == -1
                or
                start_array < start_object
            )
        ):

            start = start_array
            end = response.rfind("]")


        else:

            start = start_object
            end = response.rfind("}")



        json_text = response[start:end+1]



        try:

            return json.loads(
                json_text
            )



        except json.JSONDecodeError as e:


            print(
                "JSON error:",
                e
            )


            print(
                "Trying JSON repair..."
            )


            # Fix invalid control characters

            json_text = re.sub(
                r'[\x00-\x08\x0b\x0c\x0e-\x1f]',
                '',
                json_text
            )



            # Fix unescaped new lines

            json_text = re.sub(
                r'(?<!\\)\n',
                r'\\n',
                json_text
            )


            try:

                return json.loads(
                    json_text
                )


            except Exception as e:


                print(
                    "JSON repair failed:",
                    e
                )


                return {}