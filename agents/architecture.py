import json
import re

from core.ai_client import AIClient


class ArchitectureAgent:


    def __init__(self):

        self.ai = AIClient()



    def design(
        self,
        project_description
    ):


        system_prompt = """
You are an architecture designer.

Your ONLY output must be valid JSON.

No explanation.
No markdown.
No code fences.

Return:

{
    "project_name": "ProjectName",
    "backend_apps": [],
    "frontend_pages": []
}

Design a clean full-stack architecture.
"""


        response = self.ai.chat(
            system_prompt=system_prompt,
            user_prompt=project_description,
            agent="architect"
        )



        print(
            "\n========== ARCHITECTURE RAW RESPONSE ==========\n"
        )

        print(response)

        print(
            "\n===============================================\n"
        )



        if not response:

            return self.default_architecture()



        response = (
            response
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )



        match = re.search(
            r"\{[\s\S]*\}",
            response
        )


        if match:


            try:


                architecture = json.loads(
                    match.group()
                )


                return self.validate(
                    architecture
                )


            except json.JSONDecodeError as e:


                print(
                    "Architecture JSON error:",
                    e
                )



        print(
            "Using default architecture..."
        )


        return self.default_architecture()



    def validate(
        self,
        architecture
    ):


        architecture.setdefault(
            "project_name",
            "GeneratedProject"
        )


        architecture.setdefault(
            "backend_apps",
            [
                "users",
                "products",
                "orders",
                "cart"
            ]
        )


        architecture.setdefault(
            "frontend_pages",
            [
                "Home",
                "Products",
                "Cart",
                "Checkout",
                "Login",
                "Register"
            ]
        )


        return architecture



    def default_architecture(self):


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