"""Contract-driven generation of multi-resource Django + React projects.

Every artifact is derived from a validated DomainContract: model fields,
serializers (including reverse relations), viewsets, routers, migrations,
generated API tests, the React API client, per-resource components and pages.
There is no domain knowledge in this module beyond field types and relations.
"""

from pathlib import Path
import shutil

from core.domain import class_name, plural_name
from core.project_contract import api_names

SCALAR_MODEL = {
    "text": "TextField",
    "int": "IntegerField",
    "float": "FloatField",
    "decimal": "DecimalField",
    "bool": "BooleanField",
    "date": "DateField",
    "datetime": "DateTimeField",
}

SCALAR_IMPORTS = {
    "decimal": "from decimal import Decimal\n",
}

PY_LITERAL = {
    "str": lambda spec: repr(f"Sample {spec.name.replace('_', ' ')}"),
    "text": lambda spec: repr(f"Sample {spec.name.replace('_', ' ')} content"),
    "int": lambda spec: "3",
    "float": lambda spec: "2.5",
    "decimal": lambda spec: '"2.50"',
    "bool": lambda spec: "False",
    "date": lambda spec: '"2024-01-01"',
    "datetime": lambda spec: '"2024-01-01T00:00:00Z"',
}

JS_INPUT = {
    "int": ("number", "Number(value)"),
    "float": ("number", "Number(value)"),
    "decimal": ("number", "Number(value)"),
    "bool": ("checkbox", "value"),
    "date": ("date", "value"),
    "datetime": ("datetime-local", "value"),
    "text": ("textarea", "value"),
    "str": ("text", "value"),
}


class DomainGenerationError(ValueError):
    """The contract cannot be rendered into a runnable project."""


def _write(destination, files):
    for relative, content in files.items():
        path = Path(destination) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


class DomainTemplateGeneratorAgent:
    """Deterministic generator for any validated multi-resource contract."""

    def __init__(self, template_root=None):
        # Resolved from the package, not the working directory: generation must
        # not depend on where the CLI happens to be started from.
        self.template_root = Path(template_root or Path(__file__).resolve().parents[1] / "templates")

    def _copy(self, name, destination):
        source = self.template_root / name
        if not source.exists():
            raise DomainGenerationError(f"Template folder not found: {source}")
        shutil.copytree(source, destination, dirs_exist_ok=True)

    # ------------------------------------------------------------------ Django
    def generate_backend(self, workspace, contract):
        destination = Path(workspace.root) / "backend"
        self._copy("django", destination)
        apps = [f"apps.{resource.name}" for resource in contract.resources]
        settings = self._settings_source(contract)
        urls = self._config_urls_source(contract)
        files = {
            "config/settings.py": settings,
            "config/urls.py": urls,
            "apps/__init__.py": "",
        }
        for resource in contract.resources:
            app_dir = f"apps/{resource.name}"
            files[f"{app_dir}/__init__.py"] = ""
            files[f"{app_dir}/apps.py"] = self._apps_source(resource)
            files[f"{app_dir}/models.py"] = self._models_source(resource, contract)
            files[f"{app_dir}/serializers.py"] = self._serializers_source(resource, contract)
            files[f"{app_dir}/views.py"] = self._views_source(resource)
            files[f"{app_dir}/urls.py"] = self._urls_source(resource)
            files[f"{app_dir}/tests.py"] = self._tests_source(resource, contract)
            files[f"{app_dir}/migrations/__init__.py"] = ""
            files[f"{app_dir}/migrations/0001_initial.py"] = self._migration_source(resource, contract)
        _write(destination, files)
        print(f"Django domain scaffold written: {', '.join(resource.name for resource in contract.resources)} ({len(apps)} app(s))")

    @staticmethod
    def _settings_source(contract):
        installed = "\n".join(f'    "apps.{resource.name}",' for resource in contract.resources)
        return '''from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "development-only-secret"
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
__APPS__
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
WSGI_APPLICATION = "config.wsgi.application"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = []
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
REST_FRAMEWORK = {"DEFAULT_PAGINATION_CLASS": None}
'''.replace("__APPS__", installed)

    @staticmethod
    def _config_urls_source(contract):
        routes = "\n".join(
            f'    path("api/{resource.api_path}/", include("apps.{resource.name}.urls")),'
            for resource in contract.resources
        )
        return f'''from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
{routes}
]
'''

    @staticmethod
    def _apps_source(resource):
        return f'''from django.apps import AppConfig


class {resource.model}Config(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.{resource.name}"
'''

    # -- models -------------------------------------------------------------
    def _models_source(self, resource, contract):
        lines = ["from django.db import models"]
        uses_decimal = any(field.type == "decimal" for field in resource.fields)
        if uses_decimal:
            lines += ["from decimal import Decimal"]
        lines += ["", "", f"class {resource.model}(models.Model):"]
        body = self._model_field_lines(resource, contract)
        lines += body
        lines.append("    created_at = models.DateTimeField(auto_now_add=True)")
        label = next((field.name for field in resource.fields if field.type in {"str", "text"}), None)
        lines += ["", "    def __str__(self):"]
        if label:
            lines.append(f'        return str(self.{label}) or f"{resource.model} {{self.pk}}"')
        else:
            lines.append(f'        return f"{resource.model} {{self.pk}}"')
        lines += ["", "    class Meta:", '        ordering = ["-created_at"]', ""]
        return "\n".join(lines)

    def _model_field_lines(self, resource, contract):
        lines = []
        for field in resource.fields:
            if field.relation == "fk":
                related = contract.get(field.related_to)
                args = [
                    f'"{related.name}.{related.model}"',
                    f"on_delete=models.{field.on_delete}",
                    f'related_name="{plural_name(resource.name)}"',
                ]
                if not field.required:
                    args += ["null=True", "blank=True"]
                lines.append(f"    {field.name} = models.ForeignKey({', '.join(args)})")
                continue
            if field.relation == "m2m":
                related = contract.get(field.related_to)
                lines.append(
                    f'    {field.name} = models.ManyToManyField("{related.name}.{related.model}", '
                    f'related_name="{plural_name(resource.name)}", blank=True)'
                )
                continue
            if field.type == "str":
                args = [f"max_length={field.max_length}"]
                if field.choices:
                    args.append("choices=" + repr([(choice, choice) for choice in field.choices]).replace("'", '"'))
                if field.default is not None:
                    args.append(f"default={field.default!r}")
                if not field.required and field.default is None:
                    args.append("blank=True")
                lines.append(f"    {field.name} = models.CharField({', '.join(args)})")
                continue
            if field.type == "text":
                args = []
                if not field.required:
                    args.append("blank=True")
                if field.default is not None:
                    args.append(f"default={field.default!r}")
                lines.append(f"    {field.name} = models.TextField({', '.join(args)})")
                continue
            if field.type == "bool":
                if field.default is not None:
                    args = [f"default={bool(field.default)}"]
                elif field.required:
                    args = []
                else:
                    args = ["default=False"]
                lines.append(f"    {field.name} = models.BooleanField({', '.join(args)})")
                continue
            if field.type == "decimal":
                args = ["max_digits=12", "decimal_places=2"]
                if not field.required:
                    args += ["null=True", "blank=True"]
                if field.default is not None:
                    args.append(f"default={field.default!r}")
                lines.append(f"    {field.name} = models.DecimalField({', '.join(args)})")
                continue
            model_name = SCALAR_MODEL[field.type]
            args = []
            if not field.required:
                args += ["null=True", "blank=True"]
            if field.default is not None:
                args.append(f"default={field.default!r}")
            lines.append(f"    {field.name} = models.{model_name}({', '.join(args)})")
        return lines

    # -- serializers --------------------------------------------------------
    def _reverse_relations(self, resource, contract):
        pairs = []
        for child in contract.resources:
            for field in child.fields:
                if field.relation == "fk" and field.related_to == resource.name:
                    pairs.append((plural_name(child.name), child))
        return pairs

    def _serializers_source(self, resource, contract):
        reverse = self._reverse_relations(resource, contract)
        imports = []
        for _, child in reverse:
            imports.append(f"from apps.{child.name}.serializers import {child.model}Serializer")
        imports = sorted(set(imports))
        fields = ["id"] + [field.name for field in resource.fields] + ["created_at"]
        fields += [name for name, _ in reverse]
        read_only = ["id", "created_at"] + [name for name, _ in reverse]
        body = []
        for name, child in reverse:
            body.append(f"    {name} = {child.model}Serializer(many=True, read_only=True)")
        if body:
            body.append("")
        lines = ["from rest_framework import serializers", ""]
        lines += [f"from .models import {resource.model}"]
        lines += imports
        lines += ["", "", f"class {resource.model}Serializer(serializers.ModelSerializer):"]
        lines += body
        lines += [
            "    class Meta:",
            f"        model = {resource.model}",
            f'        fields = {fields!r}'.replace("'", '"'),
            f'        read_only_fields = {read_only!r}'.replace("'", '"'),
            "",
        ]
        return "\n".join(lines)

    @staticmethod
    def _views_source(resource):
        return f'''from rest_framework import viewsets

from .models import {resource.model}
from .serializers import {resource.model}Serializer


class {resource.model}ViewSet(viewsets.ModelViewSet):
    queryset = {resource.model}.objects.all()
    serializer_class = {resource.model}Serializer
'''

    @staticmethod
    def _urls_source(resource):
        return f'''from rest_framework.routers import DefaultRouter

from .views import {resource.model}ViewSet

router = DefaultRouter()
router.register("", {resource.model}ViewSet, basename="{resource.name}")
urlpatterns = router.urls
'''

    # -- migrations ---------------------------------------------------------
    def _migration_field_lines(self, resource, contract):
        lines = [
            '                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),'
        ]
        for field in resource.fields:
            if field.relation == "fk":
                related = contract.get(field.related_to)
                args = [
                    f'to="{related.name}.{related.model}"',
                    f"on_delete=django.db.models.deletion.{field.on_delete}",
                    f'related_name="{plural_name(resource.name)}"',
                ]
                if not field.required:
                    args += ["null=True", "blank=True"]
                lines.append(f'                ("{field.name}", models.ForeignKey({", ".join(args)})),')
                continue
            if field.relation == "m2m":
                related = contract.get(field.related_to)
                lines.append(
                    f'                ("{field.name}", models.ManyToManyField(blank=True, '
                    f'related_name="{plural_name(resource.name)}", to="{related.name}.{related.model}")),'
                )
                continue
            if field.type == "str":
                args = [f"max_length={field.max_length}"]
                if field.choices:
                    args.append("choices=" + repr([(choice, choice) for choice in field.choices]).replace("'", '"'))
                if not field.required and field.default is None:
                    args.append("blank=True")
                if field.default is not None:
                    args.append(f"default={field.default!r}")
                lines.append(f'                ("{field.name}", models.CharField({", ".join(args)})),')
                continue
            if field.type == "text":
                args = [] if field.required else ["blank=True"]
                if field.default is not None:
                    args.append(f"default={field.default!r}")
                lines.append(f'                ("{field.name}", models.TextField({", ".join(args)})),')
                continue
            if field.type == "bool":
                if field.default is not None:
                    args = [f"default={bool(field.default)}"]
                elif field.required:
                    args = []
                else:
                    args = ["default=False"]
                lines.append(f'                ("{field.name}", models.BooleanField({", ".join(args)})),')
                continue
            if field.type == "decimal":
                args = ["max_digits=12", "decimal_places=2"]
                if not field.required:
                    args += ["null=True", "blank=True"]
                if field.default is not None:
                    args.append(f"default={field.default!r}")
                lines.append(
                    f'                ("{field.name}", models.DecimalField({", ".join(args)})),'
                )
                continue
            model_name = SCALAR_MODEL[field.type]
            args = []
            if not field.required:
                args += ["blank=True", "null=True"]
            if field.default is not None:
                args.append(f"default={field.default!r}")
            lines.append(f'                ("{field.name}", models.{model_name}({", ".join(args)})),')
        lines.append('                ("created_at", models.DateTimeField(auto_now_add=True)),')
        return lines

    def _migration_source(self, resource, contract):
        dependencies = set()
        for field in resource.fields:
            if field.relation in {"fk", "m2m"} and field.related_to != resource.name:
                dependencies.add(field.related_to)
        dependency_lines = "".join(
            f'\n        ("{name}", "0001_initial"),' for name in sorted(dependencies)
        )
        fields = "\n".join(self._migration_field_lines(resource, contract))
        return f'''from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [{dependency_lines}
    ]

    operations = [
        migrations.CreateModel(
            name="{resource.model}",
            fields=[
{fields}
            ],
            options={{"ordering": ["-created_at"]}},
        ),
    ]
'''

    # -- generated tests ----------------------------------------------------
    def _related_setup(self, resource, contract):
        """ORM setup lines for every FK target, emitted deepest first."""
        lines, imports, created = [], set(), set()

        def ensure(name):
            if name in created:
                return
            target = contract.get(name)
            for field in target.fields:
                if field.relation == "fk":
                    ensure(field.related_to)
                if field.relation == "m2m":
                    ensure(field.related_to)
            created.add(name)
            imports.add(f"from apps.{target.name}.models import {target.model}")
            kwargs = []
            for field in target.fields:
                if field.relation == "fk":
                    related = contract.get(field.related_to)
                    kwargs.append(f"{field.name}=self.{field.related_to}_1")
                elif field.relation == "m2m":
                    continue
                else:
                    kwargs.append(f"{field.name}={self._py_value(field)}")
            call = f"        self.{target.name}_1 = {target.model}.objects.create({', '.join(kwargs)})"
            lines.append(call)
            for field in target.fields:
                if field.relation == "m2m":
                    lines.append(
                        f"        self.{target.name}_1.{field.name}.set([self.{field.related_to}_1])"
                    )

        for field in resource.fields:
            if field.relation in {"fk", "m2m"}:
                ensure(field.related_to)
        return "\n".join(lines), sorted(imports)

    @staticmethod
    def _py_value(field):
        """A literal the generated model accepts, respecting choices."""
        if field.choices:
            return repr(str(field.choices[0]))
        return PY_LITERAL[field.type](field)

    def _test_payload_parts(self, resource):
        parts = []
        for field in resource.fields:
            if field.relation == "fk":
                parts.append(f'"{field.name}": self.{field.related_to}_1.pk')
            elif field.relation == "m2m":
                parts.append(f'"{field.name}": [self.{field.related_to}_1.pk]')
            else:
                parts.append(f'"{field.name}": {self._py_value(field)}')
        return parts

    def _tests_source(self, resource, contract):
        setup_lines, imports = self._related_setup(resource, contract)
        payload = ", ".join(self._test_payload_parts(resource))
        required = [field.name for field in resource.fields if field.required and field.relation != "m2m"]
        required_check = ""
        if required:
            checks = "\n".join(
                f'        self.assertIn("{name}", response.json())' for name in required
            )
            required_check = f'''
    def test_required_fields_are_enforced(self):
        response = self.client.post(self.list_url, {{}}, format="json")
        self.assertEqual(response.status_code, 400)
{checks}
'''
        relation_test = ""
        fk_fields = [field for field in resource.fields if field.relation == "fk"]
        if fk_fields:
            first = fk_fields[0]
            invalid_parts = []
            for field in resource.fields:
                if field.relation == "fk":
                    value = "999999" if field.name == first.name else f"self.{field.related_to}_1.pk"
                elif field.relation == "m2m":
                    value = f"[self.{field.related_to}_1.pk]"
                else:
                    value = self._py_value(field)
                invalid_parts.append(f'"{field.name}": {value}')
            invalid_payload = ", ".join(invalid_parts)
            relation_test = f'''
    def test_foreign_key_references_are_validated(self):
        invalid = self.client.post(self.list_url, {{{invalid_payload}}}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("{first.name}", invalid.json())
'''
        import_block = "\n".join(imports)
        if import_block:
            import_block += "\n"
        return f'''from django.test import TestCase
from rest_framework.test import APIClient
{import_block}
from .models import {resource.model}


class {resource.model}ApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/{resource.api_path}/"
{setup_lines}

    def test_crud_roundtrip(self):
        created = self.client.post(self.list_url, {{{payload}}}, format="json")
        self.assertEqual(created.status_code, 201)
        record = created.json()
        detail_url = f"{{self.list_url}}{{record['id']}}/"
        self.assertEqual(self.client.get(detail_url).status_code, 200)
        self.assertEqual(len(self.client.get(self.list_url).json()), 1)
        self.assertEqual(self.client.delete(detail_url).status_code, 204)
        self.assertEqual(self.client.get(detail_url).status_code, 404)
{required_check}{relation_test}
    def test_missing_record_returns_404(self):
        self.assertEqual(self.client.get(f"{{self.list_url}}999999/").status_code, 404)
'''

    # ------------------------------------------------------------------ React
    def generate_frontend(self, workspace, contract):
        destination = Path(workspace.root) / "frontend"
        self._copy("react", destination)
        files = {
            "src/api.js": self._api_source(contract),
            "src/App.jsx": self._app_source(contract),
            "src/App.css": self._css_source(),
            "vite.config.js": self._vite_source(contract),
        }
        for resource in contract.resources:
            # component_names is [Form, List, Item]: keep the role binding
            # explicit so the row renderer can never land in the list file.
            form, listing, item = resource.component_names
            files[f"src/components/{form}.jsx"] = self._form_source(resource, contract, form)
            files[f"src/components/{listing}.jsx"] = self._list_source(resource, listing, item)
            files[f"src/components/{item}.jsx"] = self._item_source(resource, contract, item)
            files[f"src/pages/{resource.page_name}.jsx"] = self._page_source(resource, contract)
        _write(destination, files)
        self._assert_component_roles(destination, contract)
        print(f"React domain scaffold written: {', '.join(resource.page_name for resource in contract.resources)}")

    @staticmethod
    def _assert_component_roles(destination, contract):
        """Fail loudly if a file does not hold the component its name promises.

        A list file renders `items` and imports the row component; a row file
        renders one `item`; a form file receives `onCreate`. The check reads the
        bytes that were just written, so a swapped role cannot ship silently.
        """
        problems = []
        seen = {}
        components = Path(destination) / "src" / "components"
        for resource in contract.resources:
            form, listing, item = resource.component_names
            for name, role in ((form, "form"), (listing, "list"), (item, "item")):
                key = name.lower()
                if key in seen and seen[key] != resource.name:
                    problems.append(
                        f"component name {name} is claimed by both {seen[key]} and {resource.name}"
                    )
                seen[key] = resource.name
            list_source = (components / f"{listing}.jsx").read_text(encoding="utf-8")
            item_source = (components / f"{item}.jsx").read_text(encoding="utf-8")
            form_source = (components / f"{form}.jsx").read_text(encoding="utf-8")
            if f"export default function {listing}(" not in list_source or "items" not in list_source:
                problems.append(f"{listing}.jsx is not a list component (needs an items prop)")
            if f'import {item} from "./{item}.jsx"' not in list_source:
                problems.append(f"{listing}.jsx does not import its row component {item}")
            if f"export default function {item}(" not in item_source or "{ item" not in item_source:
                problems.append(f"{item}.jsx is not a single-row component (needs an item prop)")
            if "items.map" in item_source:
                problems.append(f"{item}.jsx renders a list; a row component must not map items")
            if f"export default function {form}(" not in form_source or "onCreate" not in form_source:
                problems.append(f"{form}.jsx is not a form component (needs an onCreate prop)")
        if problems:
            raise ValueError("React component role check failed: " + "; ".join(problems))

    @staticmethod
    def _vite_source(contract):
        return '''import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const apiTarget = process.env.VITE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";
const proxy = {
  "/api": {
    target: apiTarget,
    changeOrigin: true,
  },
};

export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
});
'''

    @staticmethod
    def _api_source(contract):
        blocks = []
        exports = []
        for resource in contract.resources:
            functions = api_names(resource.name)
            blocks.append(
                f'const {resource.name.upper()}_URL = `${{API_BASE}}/{resource.api_path}/`;'
            )
            exports += [
                f'''export function {functions["list"]}() {{
  return request({resource.name.upper()}_URL);
}}''',
                f'''export function {functions["create"]}(payload) {{
  return request({resource.name.upper()}_URL, {{ method: "POST", body: JSON.stringify(payload) }});
}}''',
                f'''export function {functions["update"]}(id, payload) {{
  return request(`${{{resource.name.upper()}_URL}}${{id}}/`, {{ method: "PATCH", body: JSON.stringify(payload) }});
}}''',
                f'''export function {functions["delete"]}(id) {{
  return request(`${{{resource.name.upper()}_URL}}${{id}}/`, {{ method: "DELETE" }});
}}''',
            ]
        header = '''const API_BASE = (import.meta.env.VITE_API_BASE ?? "/api").replace(/\\/$/, "");

function formatError(data) {
  if (!data || typeof data !== "object") {
    return "";
  }
  if (typeof data.detail === "string") {
    return data.detail;
  }
  return Object.entries(data)
    .map(([field, messages]) => `${field}: ${Array.isArray(messages) ? messages.join(" ") : messages}`)
    .join("\\n");
}

async function request(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (response.status === 204) {
    return null;
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = formatError(data);
    throw new Error(detail || `Request failed with status ${response.status}`);
  }
  return data;
}
'''
        return "\n".join([header] + blocks + ["", "\n\n".join(exports), ""])

    @staticmethod
    def _field_label(field):
        return field.name.replace("_", " ").capitalize()

    def _form_source(self, resource, contract, component):
        form = resource.component_names[0]
        fields = resource.fields
        state_lines = []
        inputs = []
        payload_fields = []
        for field in fields:
            if field.relation == "fk":
                related = contract.get(field.related_to)
                state_lines.append(f'  const [{field.name}, set{field.name.capitalize()}] = useState("");')
                inputs.append(
                    f'''        <label className="field">
          <span>{self._field_label(field)} ({related.model} id)</span>
          <input type="number" value={{{field.name}}} placeholder="ID of an existing {related.name}" onChange={{(event) => set{field.name.capitalize()}(event.target.value)}} />
        </label>'''
                )
                payload_fields.append(f'{field.name}: {field.name} === "" ? null : Number({field.name})')
                continue
            if field.relation == "m2m":
                related = contract.get(field.related_to)
                state_lines.append(f'  const [{field.name}, set{field.name.capitalize()}] = useState("");')
                inputs.append(
                    f'''        <label className="field">
          <span>{self._field_label(field)} ({related.model} ids, comma separated)</span>
          <input type="text" value={{{field.name}}} onChange={{(event) => set{field.name.capitalize()}(event.target.value)}} />
        </label>'''
                )
                payload_fields.append(
                    f'{field.name}: {field.name}.split(",").map((entry) => Number(entry.trim())).filter((entry) => !Number.isNaN(entry))'
                )
                continue
            input_type, cast = JS_INPUT[field.type]
            state_lines.append(
                f'  const [{field.name}, set{field.name.capitalize()}] = useState({self._js_initial(field)});'
            )
            if field.choices:
                options = "".join(
                    f'\n            <option key="{choice}" value="{choice}">{choice}</option>'
                    for choice in field.choices
                )
                inputs.append(
                    f'''        <label className="field">
          <span>{self._field_label(field)}</span>
          <select value={{{field.name}}} onChange={{(event) => set{field.name.capitalize()}(event.target.value)}}>{options}
          </select>
        </label>'''
                )
            elif field.type == "text":
                inputs.append(
                    f'''        <label className="field">
          <span>{self._field_label(field)}</span>
          <textarea value={{{field.name}}} onChange={{(event) => set{field.name.capitalize()}(event.target.value)}} />
        </label>'''
                )
            elif field.type == "bool":
                inputs.append(
                    f'''        <label className="field field--inline">
          <span>{self._field_label(field)}</span>
          <input type="checkbox" checked={{{field.name}}} onChange={{(event) => set{field.name.capitalize()}(event.target.checked)}} />
        </label>'''
                )
            else:
                inputs.append(
                    f'''        <label className="field">
          <span>{self._field_label(field)}</span>
          <input type="{input_type}" value={{{field.name}}} onChange={{(event) => set{field.name.capitalize()}({cast})}} />
        </label>'''
                )
            payload_fields.append(f"{field.name}: {field.name}")
        required = [field for field in fields if field.required and field.relation != "m2m"]
        validation = "".join(
            f'\n      if (!String({field.name}).trim()) {{\n        setError("A {field.name.replace("_", " ")} is required.");\n        return;\n      }}'
            for field in required
            if field.relation != "fk"
        )
        resets = "".join(
            f'\n      set{field.name.capitalize()}({self._js_initial(field)});'
            for field in fields
            if field.relation not in {"fk", "m2m"}
        )
        payload_lines = ",\n        ".join(payload_fields)
        setup = "\n".join(state_lines)
        inputs_block = "\n".join(inputs)
        return f'''import {{ useState }} from "react";

export default function {component}({{ onCreate }}) {{
{setup}
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {{
    event.preventDefault();
    const payload = {{
        {payload_lines},
    }};
    setSaving(true);
    setError("");{validation}
    try {{
      await onCreate(payload);{resets}
    }} catch (submitError) {{
      setError(submitError.message || "Could not save the record.");
    }} finally {{
      setSaving(false);
    }}
  }}

  return (
    <form className="item-form" onSubmit={{handleSubmit}}>
      <div className="item-form__fields">
{inputs_block}
      </div>
      <button type="submit" className="button button--primary" disabled={{saving}}>
        {{saving ? "Saving..." : "Add"}}
      </button>
      {{error ? <p className="form-error" role="alert">{{error}}</p> : null}}
    </form>
  );
}}
'''

    @staticmethod
    def _js_initial(field):
        if field.relation == "m2m":
            return '""'
        if field.choices:
            return repr(str(field.choices[0]))
        if field.type == "bool":
            return "true" if field.default else "false"
        if field.type in {"int", "float", "decimal"}:
            return "0" if field.default is None else str(field.default)
        if field.default is not None:
            return repr(str(field.default))
        return '""'

    def _display_fields(self, resource):
        return [field for field in resource.fields if field.relation != "m2m"]

    def _item_source(self, resource, contract, component):
        fields = resource.fields
        display = "".join(
            f'\n          <p className="item__description">{self._field_label(field)}: {{item.{field.name if field.relation != "fk" else field.name}}}</p>'
            for field in self._display_fields(resource)
            if field.type not in {"str"} or field.name != "title"
        )
        title_field = next((field for field in fields if field.type == "str"), None)
        title_expr = "{item." + (title_field.name if title_field else "id") + "}"
        bool_field = next((field for field in fields if field.type == "bool" and field.relation == ""), None)
        toggle_block = ""
        if bool_field:
            toggle_block = f'''
          <label className="item__check">
            <input
              type="checkbox"
              checked={{Boolean(item.{bool_field.name})}}
              disabled={{busy}}
              onChange={{() => run(() => onToggle(item))}}
              aria-label={{`Toggle {bool_field.name} for ${{item.{title_field.name if title_field else "id"}}}`}}
            />
          </label>'''
        defaults = ", ".join(
            f'{field.name}: item.{field.name} ?? {self._js_initial(field)}'
            for field in fields
            if field.relation != "m2m"
        )
        edit_inputs = []
        for field in fields:
            if field.relation == "m2m":
                continue
            if field.type == "bool":
                edit_inputs.append(
                    f'\n            <label className="field field--inline"><span>{self._field_label(field)}</span>'
                    f'<input type="checkbox" checked={{Boolean(edit.{field.name})}} onChange={{(event) => setEdit({{...edit, {field.name}: event.target.checked}})}} /></label>'
                )
            else:
                input_type = "number" if field.type in {"int", "float", "decimal"} or field.relation == "fk" else ("date" if field.type == "date" else "text")
                edit_inputs.append(
                    f'\n            <label className="field"><span>{self._field_label(field)}</span>'
                    f'<input type="{input_type}" value={{edit.{field.name} ?? ""}} onChange={{(event) => setEdit({{...edit, {field.name}: event.target.value}})}} /></label>'
                )
        edit_block = "\n".join(edit_inputs)
        return f'''import {{ useState }} from "react";

export default function {component}({{ item, onToggle, onUpdate, onDelete }}) {{
  const [editing, setEditing] = useState(false);
  const [edit, setEdit] = useState({{{defaults}}});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(action) {{
    setBusy(true);
    setError("");
    try {{
      await action();
    }} catch (actionError) {{
      setError(actionError.message || "The action failed.");
    }} finally {{
      setBusy(false);
    }}
  }}

  async function handleSave(event) {{
    event.preventDefault();
    await run(async () => {{
      await onUpdate(item, edit);
      setEditing(false);
    }});
  }}

  return (
    <li className="item">
      {{editing ? (
        <form className="item__edit" onSubmit={{handleSave}}>
{edit_block}
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={{busy}}>Save</button>
            <button type="button" className="button" onClick={{() => setEditing(false)}} disabled={{busy}}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">{toggle_block}
          <div className="item__text">
            <p className="item__title">{title_expr}</p>{display}
          </div>
          <div className="item__actions">
            <button type="button" className="button" onClick={{() => setEditing(true)}} disabled={{busy}}>Edit</button>
            <button type="button" className="button button--danger" onClick={{() => run(() => onDelete(item))}} disabled={{busy}}>
              Delete
            </button>
          </div>
        </div>
      )}}
      {{error ? <p className="form-error" role="alert">{{error}}</p> : null}}
    </li>
  );
}}
'''

    @staticmethod
    def _list_source(resource, listing, item):
        return f'''import {item} from "./{item}.jsx";

export default function {listing}({{ items, onToggle, onUpdate, onDelete }}) {{
  if (!items.length) {{
    return <p className="empty-state">No records yet. Add the first one above.</p>;
  }}
  return (
    <ul className="item-list">
      {{items.map((item) => (
        <{item}
          key={{item.id}}
          item={{item}}
          onToggle={{onToggle}}
          onUpdate={{onUpdate}}
          onDelete={{onDelete}}
        />
      ))}}
    </ul>
  );
}}
'''

    def _page_source(self, resource, contract):
        form, listing, _ = resource.component_names
        bool_field = next((field for field in resource.fields if field.type == "bool" and not field.relation), None)
        toggle_prop = " onToggle={onToggle}" if bool_field else ""
        return f'''import {form} from "../components/{form}.jsx";
import {listing} from "../components/{listing}.jsx";

export default function {resource.page_name}({{ items, onCreate, onUpdate, onDelete, onToggle }}) {{
  return (
    <section className="page">
      <h2>{resource.model}</h2>
      <{form} onCreate={{onCreate}} />
      <{listing} items={{items}} onUpdate={{onUpdate}} onDelete={{onDelete}}{toggle_prop} />
    </section>
  );
}}
'''

    def _app_source(self, contract):
        imports = []
        loaders, creators, updaters, deleters = [], [], [], []
        for resource in contract.resources:
            name = resource.model
            names_ = api_names(resource.name)
            imports.append(f'import {resource.page_name} from "./pages/{resource.page_name}.jsx";')
            loaders.append(
                f'  {resource.name}: {names_["list"]},'
            )
            creators.append(f'  {resource.name}: {names_["create"]},')
            updaters.append(f'  {resource.name}: {names_["update"]},')
            deleters.append(f'  {resource.name}: {names_["delete"]},')
        api_imports = []
        for resource in contract.resources:
            names_ = api_names(resource.name)
            api_imports.append(
                f"  {names_['list']},\n  {names_['create']},\n  {names_['update']},\n  {names_['delete']},"
            )
        first = contract.resources[0]
        names = ", ".join(f'"{resource.name}"' for resource in contract.resources)
        initial_state = ", ".join(f"{resource.name}: []" for resource in contract.resources)
        bool_fields = {
            resource.name: next((field for field in resource.fields if field.type == "bool" and not field.relation), None)
            for resource in contract.resources
        }
        toggle_impls = []
        for resource in contract.resources:
            bool_field = bool_fields[resource.name]
            if not bool_field:
                continue
            toggle_impls.append(
                f'''  async function handleToggle{resource.model}(record) {{
    await handleUpdate("{resource.name}", record, {{ {bool_field.name}: !record.{bool_field.name} }});
  }}'''
            )
        pages = []
        for resource in contract.resources:
            toggle = f' onToggle={{handleToggle{resource.model}}}' if bool_fields[resource.name] else ""
            pages.append(
                f'''        {{active === "{resource.name}" ? (
          <{resource.page_name}
            items={{items.{resource.name}}}
            onCreate={{(payload) => handleCreate("{resource.name}", payload)}}
            onUpdate={{(record, payload) => handleUpdate("{resource.name}", record, payload)}}
            onDelete={{(record) => handleDelete("{resource.name}", record)}}{toggle}
          />
        ) : null}}'''
            )
        tabs = "\n".join(
            f'''          <button
            key="{resource.name}"
            type="button"
            className={{`tab ${{active === "{resource.name}" ? "tab--active" : ""}}`}}
            onClick={{() => setActive("{resource.name}")}}
          >
            {plural_name(resource.model).capitalize()}
          </button>'''
            for resource in contract.resources
        )
        api_block = "\n".join(api_imports)
        page_block = "\n".join(pages)
        toggle_block = "\n\n".join(toggle_impls)
        loader_block = "\n".join(loaders)
        creator_block = "\n".join(creators)
        updater_block = "\n".join(updaters)
        deleter_block = "\n".join(deleters)
        return f'''import {{ useEffect, useState }} from "react";

import "./App.css";
import {{
{api_block}
}} from "./api.js";
{chr(10).join(imports)}

const loaders = {{
{loader_block}
}};

const creators = {{
{creator_block}
}};

const updaters = {{
{updater_block}
}};

const deleters = {{
{deleter_block}
}};

const resourceNames = [{names}];

export default function App() {{
  const [active, setActive] = useState("{first.name}");
  const [items, setItems] = useState({{ {initial_state} }});
  const [error, setError] = useState("");

  useEffect(() => {{
    let alive = true;
    Promise.all(
      resourceNames.map((name) =>
        loaders[name]().then((data) => [name, Array.isArray(data) ? data : data.results ?? []])
      )
    )
      .then((entries) => {{
        if (alive) {{
          setItems((current) => ({{ ...current, ...Object.fromEntries(entries) }}));
        }}
      }})
      .catch((loadError) => {{
        if (alive) {{
          setError(loadError.message || "Could not load records from the API.");
        }}
      }});
    return () => {{
      alive = false;
    }};
  }}, []);

  async function handleCreate(resource, payload) {{
    const created = await creators[resource](payload);
    setItems((current) => ({{ ...current, [resource]: [created, ...current[resource]] }}));
  }}

  async function handleUpdate(resource, record, payload) {{
    const updated = await updaters[resource](record.id, payload);
    setItems((current) => ({{
      ...current,
      [resource]: current[resource].map((entry) => (entry.id === updated.id ? updated : entry)),
    }}));
  }}

  async function handleDelete(resource, record) {{
    await deleters[resource](record.id);
    setItems((current) => ({{
      ...current,
      [resource]: current[resource].filter((entry) => entry.id !== record.id),
    }}));
  }}

{toggle_block}

  return (
    <main className="app">
      <header className="app__header">
        <h1>{contract.project_name}</h1>
        <p className="app__subtitle">Manage {", ".join(resource.name.replace("_", " ") for resource in contract.resources)} in one place.</p>
        <nav className="tabs">
{tabs}
        </nav>
      </header>
      {{error ? (
        <p className="form-error" role="alert">
          {{error}}
        </p>
      ) : null}}
{page_block}
    </main>
  );
}}
'''

    @staticmethod
    def _css_source():
        return '''* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
  background: #f4f5f7;
  color: #1f2933;
}

.app {
  max-width: 720px;
  margin: 0 auto;
  padding: 2.5rem 1rem 4rem;
}

.app__header h1 {
  margin: 0;
  font-size: 2rem;
  letter-spacing: -0.02em;
}

.app__subtitle {
  margin: 0.35rem 0 1rem;
  color: #616e7c;
  font-size: 0.95rem;
}

.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-bottom: 1.25rem;
}

.tab {
  border: 1px solid #cbd2d9;
  background: #ffffff;
  color: #323f4b;
  border-radius: 999px;
  padding: 0.4rem 0.9rem;
  font-size: 0.85rem;
  cursor: pointer;
}

.tab--active {
  background: #3f6ad8;
  border-color: #3f6ad8;
  color: #ffffff;
}

.page h2 {
  margin: 1.25rem 0 0.75rem;
  font-size: 1.25rem;
}

.item-form {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: flex-end;
  background: #ffffff;
  padding: 1rem;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.12);
  margin-bottom: 1.5rem;
}

.item-form__fields {
  display: flex;
  flex: 1 1 320px;
  flex-direction: column;
  gap: 0.6rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.85rem;
  color: #52606d;
}

.field--inline {
  flex-direction: row;
  align-items: center;
  gap: 0.5rem;
}

.field input,
.field textarea,
.field select,
.item__edit input {
  padding: 0.55rem 0.65rem;
  border: 1px solid #cbd2d9;
  border-radius: 8px;
  font-size: 0.95rem;
  background: #fff;
  color: inherit;
}

.field input:focus,
.field textarea:focus,
.item__edit input:focus {
  outline: 2px solid #7c9cf5;
  border-color: transparent;
}

.button {
  border: 1px solid #cbd2d9;
  background: #ffffff;
  color: #323f4b;
  border-radius: 8px;
  padding: 0.5rem 0.9rem;
  font-size: 0.9rem;
  cursor: pointer;
}

.button--primary {
  background: #3f6ad8;
  border-color: #3f6ad8;
  color: #ffffff;
}

.button--danger {
  color: #b42318;
  border-color: #f1c0bb;
}

.item-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.item {
  background: #ffffff;
  border-radius: 12px;
  padding: 0.85rem 1rem;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.1);
}

.item__body {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
}

.item__check {
  padding-top: 0.2rem;
}

.item__text {
  flex: 1;
  min-width: 0;
}

.item__title {
  margin: 0;
  font-weight: 600;
  word-break: break-word;
}

.item__description {
  margin: 0.2rem 0 0;
  color: #616e7c;
  font-size: 0.9rem;
  word-break: break-word;
}

.item__actions {
  display: flex;
  gap: 0.4rem;
}

.item__edit {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.form-error {
  margin: 0.5rem 0 0;
  color: #b42318;
  font-size: 0.9rem;
  white-space: pre-line;
}

.empty-state {
  margin: 2rem 0;
  text-align: center;
  color: #7b8794;
}
'''

    # -------------------------------------------------------------------- Docs
    def generate_docs(self, workspace, contract):
        sections = [
            f"# {contract.project_name}",
            "",
            f"Generated by AI Developer for a {contract.project_type.replace('_', ' ')} project.",
            "",
            "## Domain resources",
            "",
            "| Resource | Model | API | Fields |",
            "| --- | --- | --- | --- |",
        ]
        for resource in contract.resources:
            fields = ", ".join(
                f"{field.name}:{field.type}" + (f"->{field.related_to}" if field.related_to else "")
                for field in resource.fields
            )
            sections.append(f"| {resource.name} | {resource.model} | `/api/{resource.api_path}/` | {fields} |")
        sections += [""]
        if contract.backend:
            sections += [
                "## Backend (Django REST Framework)",
                "",
                "```bash",
                "cd backend",
                "python -m pip install -r requirements.txt",
                "python manage.py migrate",
                "python manage.py runserver 8000",
                "```",
                "",
                "Every resource exposes list, create, retrieve, update and delete under its API path.",
                "Run the generated backend tests with `python manage.py test`.",
                "",
            ]
        if contract.frontend:
            sections += [
                "## Frontend (React + Vite)",
                "",
                "```bash",
                "cd frontend",
                "npm install",
                "npm run dev",
                "```",
                "",
                "Vite serves the app on `http://127.0.0.1:5173`.",
            ]
            if contract.backend:
                sections += [
                    "",
                    "Start the backend first: the dev server proxies `/api` requests to",
                    "`http://127.0.0.1:8000`. Set `VITE_API_PROXY_TARGET` to target another port.",
                ]
            sections += ["", "Production build:", "", "```bash", "npm run build", "```", ""]
        sections += [
            "## Notes",
            "",
            "- SQLite is used for local development; `db.sqlite3` is created by `migrate`.",
            "- The development settings use a placeholder `SECRET_KEY` and `DEBUG = True`.",
            "- Only the resources and fields listed above were generated.",
            "",
        ]
        _write(workspace.root, {"README.md": "\n".join(sections)})
        _write(
            workspace.root,
            {".gitignore": "node_modules/\ndist/\n__pycache__/\n*.pyc\ndb.sqlite3\n.env\n"},
        )
