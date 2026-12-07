from core.ai_client import AIClient
import json
import re


class BackendAppAgent:

    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIClient()

    def generate(self, project_description, app_task, memory):

        prompt = f"""
You are a Senior Django REST Framework developer.

Project:

{project_description}

Current Project Memory:

{memory.project}

Generate ALL files for the Django app.

App Name:

{app_task.app_name}

Files:

{app_task.files}

Return ONLY JSON.

Example:

{{
    "models.py":"...",
    "views.py":"...",
    "serializers.py":"...",
    "urls.py":"..."
}}
"""

        response = self.ai.chat(
            system_prompt="Generate project files.",
            user_prompt=prompt
        )

        response = response.replace("```json", "").replace("```", "").strip()

        match = re.search(r"\{.*\}", response, re.DOTALL)

        if not match:
            raise Exception("Invalid JSON from AI")

        return json.loads(match.group())