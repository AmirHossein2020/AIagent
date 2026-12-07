from core.json_parser import clean_json
import re

from core.ai_client import AIClient


class APIGeneratorAgent:


    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIClient()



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


Rules:

- Valid JSON only
- No markdown
- No explanation
- All values must be strings
- Escape quotes and new lines correctly

"""


        response = self.ai.chat(
            agent="frontend",
            system_prompt="Return valid JSON only.",
            user_prompt=prompt
        )


        print("\n========== API RAW ==========\n")
        print(response)
        print("\n=============================\n")


        try:

            return clean_json(response)


        except Exception as e:

            print(
                "JSON ERROR:",
                e
            )


            return {}