from agents.base_agent import BaseAgent


class FixerAgent(BaseAgent):

    def fix(
        self,
        error,
        file_content
    ):

        prompt = f"""
Fix this code.

Error:

{error}

Code:

{file_content}

Return ONLY corrected code.
"""

        return self.ai.chat(
            system_prompt="Fix Python code.",
            user_prompt=prompt
        )