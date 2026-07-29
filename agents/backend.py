from agents.base_agent import BaseAgent


class BackendAgent(BaseAgent):

    def generate(self,
                 project_description,
                 file_path,
                 memory):

        system_prompt = f"""
You are a Senior Django REST Framework Developer.

Project:

{memory.project}

Generated Files:

{list(memory.generated_files.keys())}

Generate ONLY:

{file_path}

Return ONLY code.
"""

        return self.ai.chat(
            system_prompt=system_prompt,
            user_prompt=project_description
        )