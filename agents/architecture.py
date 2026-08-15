from core.ai_client import AIClient
from core.project_contract import validate_architecture


class ArchitectureAgent:
    def __init__(self):
        self.ai = AIClient()

    def design(self, plan):
        """Organize the immutable planner scope; never rename or extend it."""
        prompt = f"""
Planner contract (immutable): {plan}

Return exactly one JSON object with project_name, backend_apps, frontend_pages.
project_name MUST be exactly {plan['project_name']}. Only organize features
explicitly in the request. Do not add auth, accounts, categories, settings,
login, registration, dashboards, pages, or dependencies unless requested.
"""
        response = self.ai.chat("Return valid JSON only.", prompt, agent="architect")
        print("\n========== ARCHITECTURE RAW RESPONSE ==========\n")
        print(response)
        print("\n===============================================\n")
        return validate_architecture(self.ai.parse_json(response), plan)
