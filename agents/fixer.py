import re

from core.ai_client import AIClient


class FixerAgent:
    name = "fixer"

    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIClient()

    def fix(self, error, project_description, project_context, target_path=None):
        if not target_path or target_path.endswith("requirements.txt"):
            # Dependencies are only repaired by the deterministic requirement
            # normalizer, never by a model.
            return {}
        prompt = f"""
You are repairing exactly one generated project file.

Target: {target_path}
Project: {project_description}
Validation error:
{error}

Existing relevant files:
{project_context}

Return only the complete plain content of {target_path}; no JSON, path,
Markdown, or explanation. Do not change requirements or introduce imports for
packages not already present in requirements.txt.
"""
        response = self.ai.chat("Return plain source code only.", prompt, agent="fixer")
        print("\n========== FIXER RESPONSE ==========\n")
        print(response)
        return self.parse_response(response, target_path)

    def parse_response(self, response, target_path=None):
        if not response or not target_path:
            return {}
        response = str(response).replace("```python", "").replace("```jsx", "").replace("```json", "").replace("```", "").strip()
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
        if isinstance(content, (dict, list)) or not str(content).strip():
            return {}
        return {"path": target_path, "content": str(content)}
