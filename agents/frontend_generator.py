from core.ai_client import AIClient
import re


class FrontendGeneratorAgent:
    name = "frontend"

    def __init__(self):
        self.ai = AIClient()

    def generate(self, project_description, file_path, memory=None, project_context=""):
        system_prompt = """
You are a senior React developer. Generate one requested project file.
Return only complete plain file content: no JSON, Markdown fences, path, or
explanation. The caller sets the path, so do not JSON-escape source code.
The result must be runnable React/Vite code and use existing files as context.
"""
        user_prompt = f"""
Project: {project_description}

Target file: {file_path}

Existing generated files:
{project_context}

Return only the complete content of {file_path}.
"""
        response = self.ai.chat(system_prompt=system_prompt, user_prompt=user_prompt, agent="frontend")
        print("\n========== FRONTEND RAW ==========\n")
        print(response)
        print("\n==================================\n")
        return self.parse_response(response, file_path)

    def parse_response(self, response, fallback_path):
        if not response:
            return {}
        response = str(response).replace("```jsx", "").replace("```javascript", "").replace("```json", "").replace("```", "").strip()
        data = self.ai.parse_json(response) if response.startswith("{") else {}
        content = data.get("content") if isinstance(data, dict) else None
        if content is None and response.startswith("{"):
            match = re.search(r'"content"\s*:\s*"', response)
            if match:
                content = response[match.end():]
                if content.endswith('"}'):
                    content = content[:-2]
                elif content.endswith('"'):
                    content = content[:-1]
        if content is None:
            content = response
        if isinstance(content, (list, dict)):
            return {}
        content = str(content)
        if not content.strip():
            return {}
        return {"path": fallback_path, "content": content}
