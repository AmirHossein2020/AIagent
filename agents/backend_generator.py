from core.ai_client import AIClient
import re


class BackendGeneratorAgent:
    name = "backend"

    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIClient()

    @staticmethod
    def _file_contract(target_file):
        """Contracts keyed by file role, never by a hardcoded resource name."""
        if target_file.endswith("settings.py"):
            return "Include the generated apps.<resource> app and 'rest_framework' in INSTALLED_APPS. Do not add JWT, CORS, User, or any third-party dependency beyond Django REST Framework."
        if target_file.endswith("config/urls.py"):
            return "Import include and expose path('api/<resource>/', include('apps.<resource>.urls')). Do not import config.views, JWT, or rest_framework_simplejwt."
        if target_file.endswith("apps.py"):
            return "Define the AppConfig for this app with name = 'apps.<resource>'. Do not register models here."
        if target_file.endswith("models.py"):
            return "Define only the requested Django model (title, description, completed, created_at). Do not define or import a custom User model."
        if target_file.endswith("serializers.py"):
            return "Import the model from .models and define its ModelSerializer. Do not import User or serializers from other apps."
        if target_file.endswith("views.py"):
            return "Use the local model and serializer only. Implement list/create and detail CRUD with DRF ModelViewSet or APIView. Do not use authentication packages or User."
        if target_file.endswith("urls.py"):
            return "Route this app's API views only. Do not add an api/v1 prefix because config.urls supplies the API prefix."
        return "Generate only the requested file and do not add dependencies."

    def generate(self, project_description, target_file, memory=None, project_context=None, resource=None, domain=None):
        system_prompt = """
You are a senior Django REST Framework engineer. Generate only one requested
file. Return its complete plain source code only: no JSON, Markdown fences,
path, or explanation. The caller already knows the target path, so source code
must never be escaped inside a JSON string.

Use Django 5.1.7 and djangorestframework 3.15.2 where applicable. Follow the
existing project structure and only import files that exist in the context.
"""
        user_prompt = f"""
Project: {project_description}

Target file: {target_file}

File contract: {self._file_contract(target_file)}

Existing files:
{project_context or ''}

Return only the complete content of {target_file}.
"""
        response = self.ai.chat(system_prompt=system_prompt, user_prompt=user_prompt, agent="backend")
        print("\n========== BACKEND RAW ==========\n")
        print(response)
        print("\n================================\n")
        return self.parse_response(response, target_file)

    def parse_response(self, response, target_file):
        if not response:
            return {}
        response = str(response).replace("```python", "").replace("```json", "").replace("```", "").strip()
        # Older providers may still follow the prior JSON protocol. Accept it
        # when valid, but never require JSON for a single source file.
        data = self.ai.parse_json(response) if response.startswith("{") else {}
        content = data.get("content") if isinstance(data, dict) else None
        if content is None and response.startswith("{"):
            # Tolerate a legacy wrapper cut off by a provider after the source
            # content. This is intentionally a fallback; new prompts use raw
            # source and valid JSON still follows the branch above.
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
            print("Empty content")
            return {}
        return {"path": target_file, "content": content}
