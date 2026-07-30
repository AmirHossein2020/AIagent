from core.json_parser import clean_json
import json
import re

from core.ai_client import AIClient


class APIGeneratorAgent:


    def __init__(self):
        self.ai = AIClient()



    def generate(self, project_description):


        prompt = f"""

You are a senior full stack developer.

Project:

{project_description}


Create API integration files for React + Django.


Return ONLY JSON:

{{
"src/api/axios.js":"javascript code",
"src/services/productService.js":"javascript code",
"src/services/authService.js":"javascript code"
}}


No markdown.
No explanation.

"""


        response = self.ai.chat(
            system_prompt="Return valid JSON only.",
            user_prompt=prompt
        )


        print("\n========== API RAW ==========\n")
        print(response)
        print("\n=============================\n")


        response = response.replace(
            "```json",
            ""
        )

        response = response.replace(
            "```",
            ""
        )


        match = re.search(
            r"\{[\s\S]*\}",
            response
        )


        if match:

            try:

                return clean_json(response)

            except Exception as e:

                print(
                    "JSON ERROR:",
                    e
                )


        return {}