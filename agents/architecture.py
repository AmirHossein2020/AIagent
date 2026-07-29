import json
import re

from core.ai_client import AIClient


class ArchitectureAgent:

    def __init__(self):
        self.ai = AIClient()

    def design(self, project_description):

        system_prompt = """
You are a Senior Software Architect.

Return ONLY valid JSON.

Example:

{
    "backend_apps": [
        "users",
        "products",
        "orders",
        "cart",
        "payments"
    ],
    "frontend_pages": [
        "Home",
        "Products",
        "ProductDetails",
        "Cart",
        "Checkout",
        "Profile"
    ]
}
"""

        response = self.ai.chat(
            system_prompt=system_prompt,
            user_prompt=project_description
        )

        print("\n========== ARCHITECTURE RAW RESPONSE ==========\n")
        print(response)
        print("\n===============================================\n")

        # Remove markdown
        response = response.replace("```json", "")
        response = response.replace("```", "")
        response = response.strip()

        # Find JSON object
        match = re.search(r"\{.*\}", response, re.DOTALL)

        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError as e:
                print("JSON Error:", e)

        # Fallback architecture
        print("Using default architecture...")

        return {
            "backend_apps": [
                "users",
                "products",
                "orders",
                "cart"
            ],
            "frontend_pages": [
                "Home",
                "Products",
                "Cart",
                "Checkout",
                "Login",
                "Register"
            ]
        }