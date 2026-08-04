import json
import re

from core.ai_client import AIClient


class FixerAgent:

    name = "fixer"

    def __init__(self):

        self.ai = AIClient()



    def fix(
        self,
        error,
        project_description
    ):


        prompt = f"""

You are a senior software engineer.

Repair this project.

ERROR:

{error}


PROJECT:

{project_description}


Return ONLY JSON.

Format:

{{
    "path": "backend/file.py",
    "content": "complete fixed file content"
}}


Rules:

- Return only ONE file.
- Fix only the required file.
- No markdown.
- No explanation.
- No ``` blocks.
- Escape JSON correctly.
- Content must be complete.

"""


        response = self.ai.chat(

            system_prompt="Return only valid JSON object.",

            user_prompt=prompt,
            agent="fixer"

        )


        print(
            "\n========== FIXER RESPONSE ==========\n"
        )

        print(response)



        return self.parse_response(response)




    def parse_response(
        self,
        response
    ):


        response = response.strip()



        # Remove markdown

        response = (
            response
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )



        # Find JSON object

        match = re.search(
            r"\{[\s\S]*\}",
            response
        )


        if not match:

            print(
                "No JSON object found"
            )

            return {}



        json_text = match.group()



        try:

            data = json.loads(
                json_text
            )


        except json.JSONDecodeError as e:


            print(
                "JSON decode error:",
                e
            )


            # Repair common AI newline issues

            json_text = (
                json_text
                .replace("\n", "\\n")
                .replace("\t", "\\t")
            )


            try:

                data = json.loads(
                    json_text
                )


            except Exception:


                return {}




        if not isinstance(data, dict):

            print(
                "Fixer response is not object"
            )

            return {}




        path = data.get(
            "path"
        )


        content = data.get(
            "content"
        )



        if not path or content is None:


            print(
                "Invalid fixer response"
            )

            return {}



        return {

            "path": path,

            "content": content

        }