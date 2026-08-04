import json
import re

from core.ai_client import AIClient

ai = AIClient()


class ManagerAgent:

    name = "planner"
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
"""

        response = ai.chat(
            system_prompt=system_prompt,
            user_prompt=project_description,
            agent="planner"
        )

        print("\n========== AI RAW RESPONSE ==========")
        print(response)
        print("=====================================\n")

        # Try to parse directly
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # If AI returned markdown or extra text, extract JSON
        match = re.search(r"\{.*\}", response, re.DOTALL)

        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError as e:
                raise ValueError(
                    f"AI returned invalid JSON:\n\n{match.group()}"
                ) from e

        raise ValueError(
            f"Could not find JSON in AI response:\n\n{response}"
        )