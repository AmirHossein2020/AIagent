from agents.base_agent import BaseAgent


class ReviewerAgent(BaseAgent):

    def review(self, file_path, code):

        prompt = f"""
You are a Senior Code Reviewer.

Review this file.

File:

{file_path}

Code:

{code}

If the code is correct reply exactly:

APPROVED

Otherwise return ONLY the corrected code.
"""

        return self.ai.chat(
            system_prompt="Review code.",
            user_prompt=prompt
        )