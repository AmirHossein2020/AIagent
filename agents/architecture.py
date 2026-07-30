import json
import re

from core.ai_client import AIClient


class ArchitectureAgent:

    def __init__(self):
        self.ai = AIClient()


    def design(self, project_description):

        system_prompt = """
You are a JSON API.

Your ONLY job is to output valid JSON.

Rules:
- No explanation
- No markdown
- No ``` blocks
- Only JSON

Return exactly:

{
    "project_name": "ProjectName",
    "backend_apps": [
        "users",
        "products",
        "orders"
    ],
    "frontend_pages": [
        "Home",
        "Products"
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


        # Clean response
        response = response.replace(
            "```json",
            ""
        )

        response = response.replace(
            "```",
            ""
        )

        response = response.strip()


        # Extract JSON
        match = re.search(
            r"\{[\s\S]*\}",
            response
        )


        if match:

            json_text = match.group()

            try:

                architecture = json.loads(
                    json_text
                )


                # Validate required keys

                if "project_name" not in architecture:

                        architecture["project_name"] = architecture.get(
                            "name",
                            "GeneratedProject"
                        )


                if "backend_apps" not in architecture:

                        architecture["backend_apps"] = [
                            "users",
                            "products",
                            "orders",
                            "cart"
                        ]


                if "frontend_pages" not in architecture:

                        architecture["frontend_pages"] = [
                            "Home",
                            "Products",
                            "Cart",
                            "Checkout",
                            "Login",
                            "Register"
                        ]


                return architecture



            except json.JSONDecodeError as e:

                print(
                    "JSON Error:",
                    e
                )


        # Fallback
        print(
            "Using default architecture..."
        )


        return {
            "project_name": "GeneratedProject",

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