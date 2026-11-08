from core.ai_client import AIClient
from core.project_contract import api_names
import re


class FrontendGeneratorAgent:
    name = "frontend"

    def __init__(self):
        self.ai = AIClient()

    @staticmethod
    def _file_contract(file_path, resource="todo"):
        functions = api_names(resource)
        name = "".join(part.capitalize() for part in str(resource).split("_") if part) or "Item"
        if file_path.endswith("App.jsx"):
            return (
                "Implement only the requested interface. Reuse the existing components with their exact prop names: "
                f"<{name}Form onCreate={{handleCreate}} /> and <{name}List items={{items}} onToggle={{handleToggle}} "
                f"onUpdate={{handleUpdate}} onDelete={{handleDelete}} />. Reuse the shared API client by "
                f"importing from './api.js' ({functions['list']}, {functions['create']}, {functions['update']}, "
                f"{functions['delete']}). Records have the fields id, title, description, completed, created_at. "
                "Keep the add, edit, complete and delete actions wired to those helpers. Keep the "
                "import \"./App.css\" stylesheet import, render the page heading as <h1>, and show request "
                "failures in a role=\"alert\" element. "
                "Do not add packages, routing, authentication, a second API client, or backend code."
            )
        if file_path.endswith("Form.jsx"):
            return "Import only React hooks. Export the form component accepting onCreate; await onCreate({ title, description }) and show errors. Do not use axios, router, or fetch."
        if file_path.endswith("List.jsx"):
            return "Import only React and the sibling item component. Export the list component accepting items plus onToggle, onUpdate and onDelete handlers. Do not import packages."
        if file_path.endswith("Item.jsx"):
            return "Import only React hooks. Export the item component accepting item, onToggle, onUpdate and onDelete. Provide edit, complete and delete controls. Do not import packages."
        return "Use only dependencies already in package.json."

    def generate(self, project_description, file_path, memory=None, project_context="", resource=None):
        if resource is None:
            project = getattr(memory, "project", None) or {}
            resource = project.get("resource", "item")
        system_prompt = """
You are a senior React developer. Generate one requested project file.
Return only complete plain file content: no JSON, Markdown fences, path, or
explanation. The caller sets the path, so do not JSON-escape source code.
The result must be runnable React/Vite code and use existing files as context.
"""
        user_prompt = f"""
Project: {project_description}

Target file: {file_path}

File contract: {self._file_contract(file_path, resource)}

Existing generated files:
{project_context}

Architecture metadata:
{memory.recall("architecture") if memory else {}}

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
