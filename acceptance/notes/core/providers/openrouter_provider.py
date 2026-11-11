from openai import OpenAI
import os


class OpenRouterProvider:


    name = "OpenRouter"


    def __init__(self):

        self.client = OpenAI(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            base_url="https://openrouter.ai/api/v1"
        )


    def chat(
        self,
        system_prompt,
        user_prompt
    ):

        response = self.client.chat.completions.create(

            model="qwen/qwen-2.5-coder-32b-instruct",

            messages=[

                {
                    "role":"system",
                    "content":system_prompt
                },

                {
                    "role":"user",
                    "content":user_prompt
                }

            ],

            temperature=0.1

        )


        return response.choices[0].message.content