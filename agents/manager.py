import json
import re

from core.ai_client import AIClient
from core.project_contract import validate_plan

class ManagerAgent:

    name = "planner"
    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIClient()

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
- Describe the DOMAIN the user asked for, not a generic CRUD app.

Return exactly this format:

{
    "project_name": "",
    "project_type": "api_only | frontend_only | full_stack",
    "description": "",
    "resources": [
        {
            "name": "snake_case singular entity name",
            "fields": [
                {
                    "name": "snake_case field name",
                    "type": "str | text | int | float | decimal | bool | date | datetime",
                    "required": true,
                    "default": "optional default value",
                    "choices": ["optional", "allowed", "values"],
                    "relation": "fk | m2m",
                    "related_to": "name of another resource"
                }
            ]
        }
    ],
    "backend_tasks": [
        "Task 1",
        "Task 2"
    ],
    "frontend_tasks": [
        "Task 1",
        "Task 2"
    ]
}

Domain rules:
- Declare every distinct entity the request describes as its own resource
  (a shopping request needs products, categories, carts and orders; a notes
  app needs notes; an inventory app needs products and stock movements).
- Every resource needs at least one field. Use realistic domain fields with
  the right type: money is decimal, quantities and counts are int, notes are
  text, timestamps are datetime.
- Express relationships explicitly with "relation" and "related_to" instead of
  duplicating a foreign key as a plain string or integer.
- Mark a field "required": true only when a record is meaningless without it.
- Do not add fields for features the request did not ask for (no owner,
  authentication, payment status, dashboards or analytics unless requested).
- Never return a single generic task-like resource for a non-task request.
- Do not declare id or created_at: every resource gets them automatically.

API documentation, Swagger, OpenAPI, and Postman are backend/tooling work,
never frontend work. Do not add features that were not requested.
"""

        last_error = ""
        # Two plan attempts stay the bound: a truncated response is retried
        # inside the provider, so it never reaches this loop.
        attempts = 2
        for attempt in range(attempts):
            final_attempt = attempt == attempts - 1
            prompt = project_description
            if last_error:
                prompt = f"{project_description}\n\nYour previous plan was rejected: {last_error}\nReturn a corrected plan."
            response = self.ai.chat(
                system_prompt=system_prompt,
                user_prompt=prompt,
                agent="planner",
            )

            print("\n========== AI RAW RESPONSE ==========")
            print(response)
            print("=====================================\n")

            data = self.ai.parse_json(response)
            if not data:
                # A truncated or empty response is not a schema problem the
                # model can fix from "invalid project_name" feedback.
                last_error = "the response contained no parsable JSON (truncated?)"
                print(f"Planner output rejected: {last_error}")
                if final_attempt:
                    raise ValueError(f"Planner returned no usable plan: {last_error}")
                continue
            try:
                return validate_plan(data, project_description)
            except ValueError as error:
                last_error = str(error)
                if final_attempt:
                    raise
                print(f"Planner output rejected: {error}")
        raise ValueError(last_error or "Planner did not return a usable plan")
