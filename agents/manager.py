import json
import re

from core.ai_client import AIClient
from core.project_contract import validate_plan

class ManagerAgent:

    name = "planner"
    def __init__(self):
        self.ai = AIClient()

    def plan_project(self, project_description: str):

        system_prompt = """
You are the Project Manager of an AI Software Development Team.

Your job is to analyze the user's software idea and create a development plan.

IMPORTANT RULES:

- Return ONLY JSON.
- Do NOT explain anything.
- Do NOT use markdown.
- Do NOT wrap the JSON in ```json.
- Do NOT invent developers or assignees.
- Do NOT include status fields.

Return exactly this format:

{
    "project_name": "",
    "project_type": "api_only | frontend_only | full_stack",
    "description": "",
    "backend_tasks": [
        "Task 1",
        "Task 2"
    ],
    "frontend_tasks": [
        "Task 1",
        "Task 2"
    ]
}

API documentation, Swagger, OpenAPI, and Postman are backend/tooling work,
never frontend work. Do not add features that were not requested.
"""

        response = self.ai.chat(
            system_prompt=system_prompt,
            user_prompt=project_description,
            agent="planner"
        )

        print("\n========== AI RAW RESPONSE ==========")
        print(response)
        print("=====================================\n")

        data = self.ai.parse_json(response)
        return validate_plan(data, project_description)
