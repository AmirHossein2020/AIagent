import json
import re
from core.json_parser import clean_json
from core.ai_client import AIClient


class FrontendGeneratorAgent:


    def __init__(self):

        self.ai = AIClient()



    def generate(
        self,
        project_description,
        page_name
    ):


        prompt = f"""

You are a React expert.

Create a React frontend file.

Project:

{project_description}


File:

{page_name}


Return only JSON.

IMPORTANT:
All code must be escaped JSON string.
Use \n for new lines.
Never put real new lines inside strings.
Format:

{{
"path":"file path",
"content":"javascript code"
}}


No markdown.
No explanation.

"""


        response = self.ai.chat(
            system_prompt="Return only JSON.",
            user_prompt=prompt
        )


        print("\n========== FRONTEND RAW ==========\n")
        print(response)
        print("\n==================================\n")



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


        return {
            "path": page_name,
            "content": ""
        }