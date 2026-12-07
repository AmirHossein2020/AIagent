from core.ai_client import AIClient
from core.project_contract import api_names
from core.domain import contract_from_plan, plural_name
from agents.frontend_runtime import app_source as render_app_source
import re


class FrontendGeneratorAgent:
    name = "frontend"

    def __init__(self, ai=None):
        self.ai = ai if ai is not None else AIClient()

    @staticmethod
    def _domain_contract(file_path, domain):
        """Describe the real generated domain instead of a fixed schema."""
        resources = domain.resources
        if file_path.endswith("appConfig.js"):
            # The only frontend file a model writes in a domain project: the
            # page copy, never the shell. Every value has a generated fallback,
            # so a wrong label cannot break navigation or a request.
            import json as _json

            labels = {
                resource.name: plural_name(resource.model).capitalize()
                for resource in resources
            }
            return (
                "Write the application page copy. Export exactly two names:\n"
                "export const APP_SUBTITLE = \"<one sentence describing what this "
                "application manages>\";\n"
                "export const PAGE_LABELS = "
                + _json.dumps(labels, indent=2)
                + ";\n"
                "Change only the label strings and the subtitle sentence; keep every "
                "key exactly as listed, keep both exports, import nothing, and do not "
                "add navigation, React code, components or API calls. The shell that "
                "renders this file is generated and is not yours to write.\n"
                "Application resources: "
                + ", ".join(f"{item.name} (fields {', '.join(f.name for f in item.fields)})" for item in resources)
                + ". Project: "
                + domain.project_name
                + "."
            )
        if file_path.endswith("App.jsx"):
            pages = ", ".join(page.page_name for page in resources)
            described = []
            imported = []
            mapping = []
            for item in resources:
                field_names = ", ".join(field.name for field in item.fields)
                described.append(f"{item.name} (/api/{item.api_path}/, fields {field_names})")
                names = api_names(item.name)
                imported.extend(
                    names[key] for key in ("list", "create", "update", "delete")
                )
                mapping.append(
                    f"  {item.name}: {{ list: {names['list']}, create: {names['create']}, "
                    f"update: {names['update']}, remove: {names['delete']} }},"
                )
            first = resources[0]
            return (
                "Compose the application shell only: render the existing pages ("
                + pages
                + "). Every page already owns its form, list and item components and receives "
                "items, onCreate, onUpdate, onDelete and onToggle props from App. "
                "Record state and record identity belong to the generated controller: import "
                "{ useResources } from './crud.js'; never call the API helpers yourself, never "
                "keep records in your own state, never compare a record with an id. "
                "Use this shape and fill in the pages you render:\n"
                "import { useState } from 'react';\n"
                "import { useResources } from './crud.js';\n"
                "import { "
                + ", ".join(imported)
                + " } from './api.js';\n"
                + "const resources = {\n"
                + "\n".join(mapping)
                + "\n};\n"
                "export default function App() {\n"
                f"  const [active, setActive] = useState('{first.name}');\n"
                "  const { items, error, create, update, remove } = useResources(resources);\n"
                "  return (<main className=\"app\">{"
                f"<{first.page_name} items={{items.{first.name}}} "
                f"onCreate={{(payload) => create('{first.name}', payload)}} "
                f"onUpdate={{(record, changes) => update('{first.name}', record, changes)}} "
                f"onDelete={{(record) => remove('{first.name}', record)}} />"
                "}</main>);\n}\n"
                "src/api.js has NO default export. Resources and their fields: "
                + "; ".join(described)
                + ". Keep the import of './App.css', render a page heading as <h1>, and show "
                "request failures in a role=\"alert\" element. Do not add packages, routing "
                "libraries, authentication, a second API client, or backend code."
            )
        resource = next(
            (
                item
                for item in resources
                if any(component in file_path for component in item.component_names)
            ),
            resources[0],
        )
        return (
            f"Reuse the generated components for '{resource.name}' with their exact prop names. "
            "Use the shared API helpers from './api.js': "
            + ", ".join(
                f"{prefix}{resource.model if prefix != 'list' else plural_name(resource.model).capitalize()}"
                for prefix in ("list", "create", "update", "delete")
            )
            + f". Records use the fields {', '.join(field.name for field in resource.fields)}, "
            "id and created_at. Use only dependencies already in package.json. "
            "Do not import axios, router or a second API client."
        )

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

    def generate(self, project_description, file_path, memory=None, project_context="", resource=None, domain=None):
        if file_path.endswith("App.jsx") and domain is not None and len(domain.resources) > 1:
            # F20: a multi-resource project has exactly one shell, and no model
            # may author a second one. A caller that still schedules App.jsx gets
            # the canonical shell directly, without a model round trip. The
            # single-resource template path keeps its own composed App.
            print("App.jsx is generated deterministically; the model is not asked for a shell.")
            return {"path": file_path, "content": render_app_source(domain)}
        if resource is None:
            project = getattr(memory, "project", None) or {}
            resource = project.get("resource", "item")
        if domain is None and getattr(memory, "project", None):
            try:
                domain = contract_from_plan(memory.project)
            except ValueError:
                domain = None
        system_prompt = """
You are a senior React developer. Generate one requested project file.
Return only complete plain file content: no JSON, Markdown fences, path, or
explanation. The caller sets the path, so do not JSON-escape source code.
The result must be runnable React/Vite code and use existing files as context.
"""
        user_prompt = f"""
Project: {project_description}

Target file: {file_path}

File contract: {self._domain_contract(file_path, domain) if domain is not None else self._file_contract(file_path, resource)}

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
        if fallback_path.endswith(".jsx") and not self._complete_component(content):
            print("The model returned an incomplete component; keeping the scaffold.")
            return {}
        return {"path": fallback_path, "content": content}

    @staticmethod
    def _complete_component(content):
        """Reject a truncated response before it costs a full npm build."""
        text = content.strip()
        if text.count("{") != text.count("}") or text.count("(") != text.count(")"):
            return False
        return text.endswith("}") or text.endswith("};")
