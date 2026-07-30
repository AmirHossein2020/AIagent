import re

from core.ai_client import AIClient


class DjangoCoreGeneratorAgent:


    def __init__(self):

        self.ai = AIClient()



    def generate(self, project_description):


        prompt = f"""
You are a Django expert.

Create the core Django project files.

Project:
{project_description}


Return ONLY valid JSON.

Important rules:
- Do not use markdown
- Do not use ``` 
- Escape all new lines inside strings using \\n
- Escape quotes inside code using \\"


Format:

{{
"manage.py":"python code",
"requirements.txt":"text",
"config/settings.py":"python code",
"config/urls.py":"python code"
}}

"""


        response = self.ai.chat(
            system_prompt="Return only valid JSON.",
            user_prompt=prompt
        )


        print("\n========== DJANGO CORE RAW ==========\n")
        print(response)
        print("\n=====================================\n")


        try:

            data = self.ai.parse_json(
                response
            )

            return data


        except Exception as e:

            print(
                "Django Core JSON ERROR:",
                e
            )


            return {
                "manage.py": "",
                "requirements.txt": "",
                "config/settings.py": "",
                "config/urls.py": ""
            }