from core.ai_client import AIClient
from core.project_contract import ArchitectureContractError, validate_architecture


class ArchitectureAgent:
    def __init__(self):
        self.ai = AIClient()

    def _prompt(self, plan, validation_error=""):
        return f"""
You are an architecture agent, not a code-generation agent.
Planner contract (immutable): {plan}

Return exactly one JSON object with this schema:
{{"project_name":"{plan['project_name']}","backend_apps":["name"],"frontend_pages":["NamePage"],"frontend_components":["NameList"]}}

Return structure and planning metadata only. Never return source code, JSX, CSS,
Python, file contents, objects inside these fields, or implementation snippets.
project_name MUST be exactly {plan['project_name']}. Preserve project_type and
only organize requested work; do not add auth, accounts, categories, settings,
login, registration, dashboards, or unrelated dependencies.
{validation_error}
"""

    def design(self, plan):
        response = self.ai.chat("Return valid architecture JSON only.", self._prompt(plan), agent="architect")
        for attempt in range(2):
            try:
                return validate_architecture(self.ai.parse_json(response), plan)
            except ArchitectureContractError as error:
                if attempt:
                    raise
                response = self.ai.chat("Return corrected architecture JSON only.", self._prompt(plan, f"Previous response was invalid: {error}"), agent="architect")
        raise ArchitectureContractError("Architecture validation failed.")
