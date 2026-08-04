import json
import ast
from core.ai_client import AIClient

class BackendGeneratorAgent:

    name = "backend"
    def __init__(self):

        self.ai = AIClient()



    def generate(
        self,
        project_description,
        target_file,
        memory=None,
        project_context=""
    ):


        system_prompt = f"""

You are a senior Django REST Framework engineer.

Return ONLY one JSON object.

NO markdown.
NO explanations.
NO code fences.

Required format:

{{
    "path": "{target_file}",
    "content": "file content"
}}


STRICT RULES:

1. JSON must be valid.
2. content MUST be a string.
3. Escape new lines as \\n.
4. Escape quotes inside content.
5. Never return arrays.
6. Never return objects inside content.
7. Never add text outside JSON.


Django version:

Django==5.1.7
djangorestframework==3.15.2


manage.py MUST be exactly:

import os
import sys


def main():

    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        "config.settings"
    )

    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()



requirements.txt MUST be exactly:

Django==5.1.7
djangorestframework==3.15.2


The project must pass:

python manage.py check
python manage.py migrate

"""


        user_prompt = f"""
Project:

{project_description}

Current Project Memory:

{memory}

Previously Generated Files:

{project_context}

Generate ONLY:

{target_file}

If this file imports or depends on existing files,
use the context above.

Return ONLY valid JSON.
"""


        response = self.ai.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            agent="backend"
        )


        print(
            "\\n========== BACKEND RAW ==========\\n"
        )

        print(response)

        print(
            "\\n================================\\n"
        )


        return self.parse_response(
            response,
            target_file
        )



    def parse_response(
        self,
        response,
        target_file
    ):


        if not response:
            return {}


        response = (
            response
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )


        # Extract JSON object

        start = response.find("{")
        end = response.rfind("}")


        if start == -1 or end == -1:

            print(
                "No JSON found"
            )

            return {}



        json_text = response[start:end+1]



        try:

            data = json.loads(
                json_text
            )


        except json.JSONDecodeError as error:


            print(
                "JSON decode failed:",
                error
            )


            # second repair

            try:

                data = ast.literal_eval(
                    json_text
                )


            except Exception as e:

                print(
                    "Repair failed:",
                    e
                )

                return {}



        if not isinstance(data, dict):

            print(
                "Response is not dictionary"
            )

            return {}



        content = data.get(
            "content",
            ""
        )


        # Fix AI returning list/dict

        if isinstance(content, list):

            content = "\n".join(
                str(x)
                for x in content
            )


        elif isinstance(content, dict):

            content = "\n".join(
                content.values()
            )


        elif not isinstance(content, str):

            content = str(content)



        if not content.strip():

            print(
                "Empty content"
            )

            return {}



        # Always force correct path

        return {


            "path": target_file,


            "content": content


        }