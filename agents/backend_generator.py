import json
import re
from core.json_parser import clean_json
from core.ai_client import AIClient


class BackendGeneratorAgent:

    def __init__(self):
        self.ai = AIClient()


    def generate(
        self,
        project_description,
        app_name
    ):

        system_prompt = """
You are a Senior Django REST Framework developer.

You must return ONLY valid JSON.

Rules:
- No markdown
- No explanation
- No ``` blocks

Return exactly:

{
    "models.py": "python code",
    "serializers.py": "python code",
    "views.py": "python code",
    "urls.py": "python code"
}
"""


        user_prompt = f"""
Create the Django REST Framework app.

Project:
{project_description}

App name:
{app_name}

Generate:

1. models.py
2. serializers.py
3. views.py
4. urls.py

Return only JSON.
"""


        response = self.ai.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt
        )


        print("\n========== BACKEND RAW RESPONSE ==========\n")
        print(response)
        print("\n===========================================\n")


        try:



            def extract_json(text):

                text = text.replace("```json", "")
                text = text.replace("```", "")

                start = text.find("{")
                end = text.rfind("}")

                if start == -1 or end == -1:
                    raise Exception("No JSON found")

                json_text = text[start:end+1]

                return json.loads(json_text)



            data = extract_json(response)


            required_files = [
                "models.py",
                "serializers.py",
                "views.py",
                "urls.py"
            ]


            for file in required_files:

                if file not in data:
                    data[file] = ""


            return data


        except Exception as error:

            print(
                "JSON ERROR:",
                error
            )

            return self.empty_files()



    def empty_files(self):

        return {

            "models.py": "",

            "serializers.py": "",

            "views.py": "",

            "urls.py": ""

        }