from agents.base_agent import BaseAgent


class BackendAgent(BaseAgent):

    def generate(
        self,
        project_description,
        file_path,
        memory=None,
        context=""
    ):

        system_prompt = f"""
You are a Senior Django REST Framework Developer.

Project Description:
{project_description}

Current Task:
Generate ONLY this file:
{file_path}

Relevant Context:
{context}

Rules:
- Generate ONLY the requested file.
- Do NOT generate any other files.
- Do NOT explain your code.
- Do NOT use markdown.
- Return ONLY the file content.
- Follow Django best practices.
- Use existing project structure.
"""

        return self.ai.chat(
            system_prompt=system_prompt,
            user_prompt=""
        )