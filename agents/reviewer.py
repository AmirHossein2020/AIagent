import json

from core.ai_client import AIClient


class ReviewerAgent:

    name = "reviewer"
    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIClient()

    def review(
        self,
        project_description,
        file_path,
        code,
        context=""
    ):

        system_prompt = """
You are a senior software architect.

Review ONE source file.

Return ONLY JSON.

{
    "approved": true,
    "reason": "",
    "suggestions": []
}

or

{
    "approved": false,
    "reason": "imports are wrong",
    "suggestions": [
        "import Product",
        "remove unused serializer"
    ]
}

No markdown.
No explanation.
"""

        user_prompt = f"""
Project:

{project_description}

Target file:

{file_path}

Existing project:

{context}

Generated code:

{code}
"""

        response = self.ai.chat(
            system_prompt,
            user_prompt,
            agent="reviewer"
        )

        try:
            return json.loads(response)
        except:
            return {
                "approved": False,
                "reason": "Reviewer JSON failed",
                "suggestions": []
            }