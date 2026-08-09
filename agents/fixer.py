from core.ai_client import AIClient


class FixerAgent:
    name = "fixer"

    def __init__(self):
        self.ai = AIClient()

    def fix(self, error, project_description, project_context, target_path=None):
        if target_path and target_path.endswith("requirements.txt"):
            # Dependency repairs are deliberately not delegated to an LLM.
            return {}
        target_rule = (
            f"- Repair ONLY this exact file: {target_path}\n- The path MUST be exactly: {target_path}\n"
            if target_path
            else "- Create only the file identified by the validation error.\n"
        )
        prompt = f"""
You are a senior software engineer repairing a generated Django + React project.

PROJECT:
{project_description}

PROJECT STRUCTURE:
{project_context}

ERROR:
{error}

Rules:
{target_rule}- Return exactly one JSON object and nothing else.
- Its only keys are "path" and "content".
- The path must start with backend/ or frontend/.
- Escape newlines in content as \\n and quotes as \\".
- Do not wrap the file content in triple quotes.
- Do not use Markdown fences or explanations.
- Never modify requirements.txt. Dependency files are repaired deterministically.

Format:
{{"path": "backend/or/frontend/file.ext", "content": "complete file content"}}
"""
        response = self.ai.chat(
            system_prompt="Return only one valid JSON object.",
            user_prompt=prompt,
            agent="fixer",
        )
        print("\n========== FIXER RESPONSE ==========\n")
        print(response)
        return self.parse_response(response, target_path)

    def parse_response(self, response, target_path=None):
        data = self.ai.parse_json(response)
        if not isinstance(data, dict):
            print("Fixer response is not an object")
            return {}

        path = data.get("path")
        content = data.get("content")
        if not isinstance(path, str) or not path.strip() or content is None:
            print("Invalid fixer response")
            return {}

        path = path.replace("\\", "/").lstrip("/")
        if not path.startswith(("backend/", "frontend/")):
            print(f"Fixer returned invalid path: {path}")
            return {}
        if target_path and path != target_path:
            print(f"Fixer changed the target path: {path}")
            return {}

        return {"path": path, "content": str(content)}
