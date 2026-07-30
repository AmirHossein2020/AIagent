import os
import json
import re

from groq import Groq
from dotenv import load_dotenv


load_dotenv()


class AIClient:


    def __init__(self):

        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY")
        )


        self.model = "llama-3.3-70b-versatile"



    def chat(
        self,
        system_prompt,
        user_prompt
    ):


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

            temperature=0.2

        )


        return response.choices[0].message.content




    def parse_json(self, response):


        # Remove markdown
        response = response.replace(
            "```json",
            ""
        )

        response = response.replace(
            "```",
            ""
        )


        # Extract JSON object

        match = re.search(
            r"\{[\s\S]*\}",
            response
        )


        if not match:

            raise Exception(
                "No JSON found"
            )


        json_text = match.group()



        try:

            return json.loads(
                json_text
            )


        except json.JSONDecodeError:


            print(
                "Trying advanced JSON repair..."
            )


            # Fix new lines inside strings

            json_text = re.sub(
                r'(?<!\\)\n',
                r'\\n',
                json_text
            )


            # Fix tabs

            json_text = json_text.replace(
                "\t",
                "\\t"
            )


            return json.loads(
                json_text
            )