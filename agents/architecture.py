from core.ai_client import AIClient
from core.project_contract import ArchitectureContractError, validate_architecture


class ArchitectureAgent:
    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIClient()

    def _prompt(self, plan, validation_error=""):
        resources = [item.get("name") for item in plan.get("resources", [])]
        return f"""
You are an architecture agent, not a code-generation agent.
Planner contract (immutable): {plan}

Planned resources (authoritative): {resources}

Return exactly one JSON object with this schema:
{{"project_name":"{plan['project_name']}","backend_apps":["one app per planned resource"],"frontend_pages":["<Resource>Page per resource"],"frontend_components":["<Resource>Form","<Resource>List","<Resource>Item per resource"]}}

Rules:
- backend_apps MUST be exactly the planned resources, one snake_case app name
  each. Never add, rename away or omit a resource.
- frontend_pages and frontend_components MUST only describe those resources.
- Return structure and planning metadata only. Never return source code, JSX,
  CSS, Python, file contents, objects inside these fields, or snippets.
- project_name MUST be exactly {plan['project_name']}.
- Do not add authentication, accounts, payments, settings, login, dashboards,
  documentation tooling or unrelated dependencies.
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
