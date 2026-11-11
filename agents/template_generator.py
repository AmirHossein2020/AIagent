from pathlib import Path
import shutil

from core.project_contract import api_names, class_name, plural_name


class TemplateGeneratorAgent:
    """Deterministic, validated scaffolds for generated projects.

    Model output is only used for the parts that genuinely vary per request.
    Everything that must be correct for the project to run (Django wiring,
    migrations, dependency files, API client, component contracts) is produced
    here so a weak model cannot silently break the deliverable.
    """

    def __init__(self, template_root=None):
        # Resolved from the package, not the working directory: generation must
        # not depend on where the CLI happens to be started from.
        self.template_root = Path(template_root or Path(__file__).resolve().parents[1] / "templates")

    def _copy(self, name, destination):
        source = self.template_root / name
        if not source.exists():
            raise FileNotFoundError(f"Template folder not found: {source}")
        shutil.copytree(source, destination, dirs_exist_ok=True)

    @staticmethod
    def _write(destination: Path, files: dict):
        for relative, content in files.items():
            path = destination / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    # ------------------------------------------------------------------ Django
    def generate(self, workspace, resource="item"):
        """Create a minimal deterministic Django REST resource project."""
        destination = workspace.root / "backend"
        self._copy("django", destination)
        resource = "".join(char for char in str(resource).lower() if char.isalnum() or char == "_") or "item"
        name = class_name(resource)

        settings = '''from pathlib import Path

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
    "apps.__RESOURCE__",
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
'''

        urls = '''from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/__RESOURCE__/", include("apps.__RESOURCE__.urls")),
]
'''

        apps_py = f'''from django.apps import AppConfig


class {name}Config(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.{resource}"
'''

        models = f'''from django.db import models


class {name}(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
'''

        serializers = f'''from rest_framework import serializers

from .models import {name}


class {name}Serializer(serializers.ModelSerializer):
    class Meta:
        model = {name}
        fields = ["id", "title", "description", "completed", "created_at"]
        read_only_fields = ["id", "created_at"]
'''

        views = f'''from rest_framework import viewsets

from .models import {name}
from .serializers import {name}Serializer


class {name}ViewSet(viewsets.ModelViewSet):
    queryset = {name}.objects.order_by("-created_at")
    serializer_class = {name}Serializer
'''

        app_urls = f'''from rest_framework.routers import DefaultRouter

from .views import {name}ViewSet

router = DefaultRouter()
router.register("", {name}ViewSet, basename="{resource}")
urlpatterns = router.urls
'''

        migration = f'''from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="{name}",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True)),
                ("completed", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
    ]
'''

        tests = f'''from django.test import TestCase
from rest_framework.test import APIClient

from .models import {name}


class {name}ApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.list_url = "/api/{resource}/"

    def test_create_list_update_complete_delete(self):
        created = self.client.post(
            self.list_url,
            {{"title": "Write tests", "description": "cover CRUD"}},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        payload = created.json()
        self.assertEqual(payload["title"], "Write tests")
        self.assertFalse(payload["completed"])
        detail_url = f"{{self.list_url}}{{payload['id']}}/"

        listed = self.client.get(self.list_url)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([item["id"] for item in listed.json()], [payload["id"]])

        updated = self.client.patch(detail_url, {{"title": "Write more tests"}}, format="json")
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["title"], "Write more tests")

        completed = self.client.patch(detail_url, {{"completed": True}}, format="json")
        self.assertEqual(completed.status_code, 200)
        self.assertTrue(completed.json()["completed"])

        deleted = self.client.delete(detail_url)
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual({name}.objects.count(), 0)

    def test_title_is_required_and_errors_are_field_scoped(self):
        response = self.client.post(self.list_url, {{"description": "no title"}}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("title", response.json())

    def test_missing_item_returns_404(self):
        self.assertEqual(self.client.get(f"{{self.list_url}}999999/").status_code, 404)
'''

        files = {
            "config/settings.py": settings.replace("__RESOURCE__", resource),
            "config/urls.py": urls.replace("__RESOURCE__", resource),
            "apps/__init__.py": "",
            f"apps/{resource}/__init__.py": "",
            f"apps/{resource}/apps.py": apps_py,
            f"apps/{resource}/models.py": models,
            f"apps/{resource}/serializers.py": serializers,
            f"apps/{resource}/views.py": views,
            f"apps/{resource}/urls.py": app_urls,
            f"apps/{resource}/tests.py": tests,
            f"apps/{resource}/migrations/__init__.py": "",
            f"apps/{resource}/migrations/0001_initial.py": migration,
        }
        self._write(destination, files)
        print(f"Django {resource} template copied.")

    # ------------------------------------------------------------------- React
    def generate_react(self, workspace):
        """Copy generic React/Vite infrastructure, never app-specific code."""
        self._copy("react", workspace.root / "frontend")
        print("React template copied.")

    def generate_react_app(self, workspace, resource, full_stack, crud=True):
        """Add a deterministic, contract-matching frontend application."""
        destination = workspace.root / "frontend"
        name = class_name(resource)
        plural = plural_name(name)
        functions = api_names(resource)

        if not crud:
            # A request that is not about records keeps the minimal template page.
            print("Minimal frontend template kept.")
            return

        if full_stack:
            api_module = '''const API_BASE = (import.meta.env.VITE_API_BASE ?? "/api").replace(/\\/$/, "");
const RESOURCE_URL = `${API_BASE}/__RESOURCE__/`;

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

export function __LIST__() {
  return request(RESOURCE_URL);
}

export function __CREATE__(payload) {
  return request(RESOURCE_URL, { method: "POST", body: JSON.stringify(payload) });
}

export function __UPDATE__(id, payload) {
  return request(`${RESOURCE_URL}${id}/`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function __DELETE__(id) {
  return request(`${RESOURCE_URL}${id}/`, { method: "DELETE" });
}
'''
            api_module = (
                api_module.replace("__RESOURCE__", resource)
                .replace("__LIST__", functions["list"])
                .replace("__CREATE__", functions["create"])
                .replace("__UPDATE__", functions["update"])
                .replace("__DELETE__", functions["delete"])
            )
            self._write(destination, {"src/api.js": api_module})
            self._write(destination, {"vite.config.js": self._vite_config(full_stack=True)})

        form = '''import { useState } from "react";

export default function __NAME__Form({ onCreate }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) {
      setError("A title is required.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      await onCreate({ title: trimmed, description: description.trim() });
      setTitle("");
      setDescription("");
    } catch (submitError) {
      setError(submitError.message || "Could not save the item.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="item-form" onSubmit={handleSubmit}>
      <div className="item-form__fields">
        <label className="field">
          <span>Title</span>
          <input
            type="text"
            value={title}
            placeholder="What needs to be done?"
            onChange={(event) => setTitle(event.target.value)}
          />
        </label>
        <label className="field">
          <span>Details (optional)</span>
          <input
            type="text"
            value={description}
            placeholder="Add a short note"
            onChange={(event) => setDescription(event.target.value)}
          />
        </label>
      </div>
      <button type="submit" className="button button--primary" disabled={saving}>
        {saving ? "Saving..." : "Add"}
      </button>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </form>
  );
}
'''

        item = '''import { useState } from "react";

export default function __NAME__Item({ item, onToggle, onUpdate, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(item.title);
  const [description, setDescription] = useState(item.description ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (actionError) {
      setError(actionError.message || "The action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSave(event) {
    event.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) {
      setError("A title is required.");
      return;
    }
    await run(async () => {
      await onUpdate(item, { title: trimmed, description: description.trim() });
      setEditing(false);
    });
  }

  return (
    <li className={`item ${item.completed ? "item--completed" : ""}`}>
      {editing ? (
        <form className="item__edit" onSubmit={handleSave}>
          <input type="text" value={title} onChange={(event) => setTitle(event.target.value)} />
          <input type="text" value={description} onChange={(event) => setDescription(event.target.value)} />
          <div className="item__actions">
            <button type="submit" className="button button--primary" disabled={busy}>Save</button>
            <button type="button" className="button" onClick={() => setEditing(false)} disabled={busy}>Cancel</button>
          </div>
        </form>
      ) : (
        <div className="item__body">
          <label className="item__check">
            <input
              type="checkbox"
              checked={item.completed}
              disabled={busy}
              onChange={() => run(() => onToggle(item))}
              aria-label={`Mark ${item.title} as ${item.completed ? "active" : "completed"}`}
            />
          </label>
          <div className="item__text">
            <p className="item__title">{item.title}</p>
            {item.description ? <p className="item__description">{item.description}</p> : null}
          </div>
          <div className="item__actions">
            <button type="button" className="button" onClick={() => setEditing(true)} disabled={busy}>Edit</button>
            <button type="button" className="button button--danger" onClick={() => run(() => onDelete(item))} disabled={busy}>
              Delete
            </button>
          </div>
        </div>
      )}
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </li>
  );
}
'''

        listing = '''import __NAME__Item from "./__NAME__Item.jsx";

export default function __NAME__List({ items, onToggle, onUpdate, onDelete }) {
  if (!items.length) {
    return <p className="empty-state">No items yet. Add the first one above.</p>;
  }
  return (
    <ul className="item-list">
      {items.map((item) => (
        <__NAME__Item
          key={item.id}
          item={item}
          onToggle={onToggle}
          onUpdate={onUpdate}
          onDelete={onDelete}
        />
      ))}
    </ul>
  );
}
'''

        if full_stack:
            app = '''import { useEffect, useState } from "react";

import __NAME__Form from "./components/__NAME__Form.jsx";
import __NAME__List from "./components/__NAME__List.jsx";
import { __CREATE__, __DELETE__, __LIST__, __UPDATE__ } from "./api.js";
import "./App.css";

export default function App() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    __LIST__()
      .then((data) => {
        if (active) {
          setItems(Array.isArray(data) ? data : data.results ?? []);
          setError("");
        }
      })
      .catch((loadError) => {
        if (active) {
          setError(loadError.message || "Could not load items from the API.");
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleCreate(payload) {
    const created = await __CREATE__(payload);
    setItems((current) => [created, ...current]);
  }

  async function handleUpdate(item, payload) {
    const updated = await __UPDATE__(item.id, payload);
    setItems((current) => current.map((entry) => (entry.id === updated.id ? updated : entry)));
  }

  async function handleToggle(item) {
    await handleUpdate(item, { completed: !item.completed });
  }

  async function handleDelete(item) {
    await __DELETE__(item.id);
    setItems((current) => current.filter((entry) => entry.id !== item.id));
  }

  return (
    <main className="app">
      <header className="app__header">
        <h1>__PLURAL__</h1>
        <p className="app__subtitle">
          {loading ? "Loading..." : `${items.filter((item) => !item.completed).length} open / ${items.length} total`}
        </p>
      </header>
      <__NAME__Form onCreate={handleCreate} />
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
      <__NAME__List items={items} onToggle={handleToggle} onUpdate={handleUpdate} onDelete={handleDelete} />
    </main>
  );
}
'''
        else:
            app = '''import { useState } from "react";

import __NAME__Form from "./components/__NAME__Form.jsx";
import __NAME__List from "./components/__NAME__List.jsx";
import "./App.css";

const initialItems = [
  { id: 1, title: "Review the plan", description: "Confirm the requested scope", completed: true },
  { id: 2, title: "Build the interface", description: "Local state only, no API calls", completed: false },
  { id: 3, title: "Check the layout", description: "Make sure it works on a phone", completed: false },
];

export default function App() {
  const [items, setItems] = useState(initialItems);

  async function handleCreate(payload) {
    setItems((current) => [
      { id: Date.now(), title: payload.title, description: payload.description, completed: false },
      ...current,
    ]);
  }

  async function handleUpdate(item, payload) {
    setItems((current) => current.map((entry) => (entry.id === item.id ? { ...entry, ...payload } : entry)));
    return { ...item, ...payload };
  }

  async function handleToggle(item) {
    await handleUpdate(item, { completed: !item.completed });
  }

  async function handleDelete(item) {
    setItems((current) => current.filter((entry) => entry.id !== item.id));
  }

  return (
    <main className="app">
      <header className="app__header">
        <h1>__PLURAL__</h1>
        <p className="app__subtitle">
          {items.filter((item) => !item.completed).length} open / {items.length} total
        </p>
      </header>
      <__NAME__Form onCreate={handleCreate} />
      <__NAME__List items={items} onToggle={handleToggle} onUpdate={handleUpdate} onDelete={handleDelete} />
    </main>
  );
}
'''

        css = '''* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
  background: #f4f5f7;
  color: #1f2933;
}

.app {
  max-width: 640px;
  margin: 0 auto;
  padding: 2.5rem 1rem 4rem;
}

.app__header h1 {
  margin: 0;
  font-size: 2rem;
  letter-spacing: -0.02em;
}

.app__subtitle {
  margin: 0.35rem 0 1.5rem;
  color: #616e7c;
  font-size: 0.95rem;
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
  flex: 1 1 260px;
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

.field input,
.item__edit input {
  padding: 0.55rem 0.65rem;
  border: 1px solid #cbd2d9;
  border-radius: 8px;
  font-size: 0.95rem;
  background: #fff;
  color: inherit;
}

.field input:focus,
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
  transition: background 0.15s ease, border-color 0.15s ease;
}

.button:hover:not(:disabled) {
  background: #f0f4f8;
}

.button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.button--primary {
  background: #3f6ad8;
  border-color: #3f6ad8;
  color: #ffffff;
}

.button--primary:hover:not(:disabled) {
  background: #3559b3;
}

.button--danger {
  color: #b42318;
  border-color: #f1c0bb;
}

.button--danger:hover:not(:disabled) {
  background: #fdecea;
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

.item--completed .item__title {
  text-decoration: line-through;
  color: #9aa5b1;
}

.item--completed .item__description {
  color: #b0b8c1;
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

@media (max-width: 480px) {
  .app {
    padding: 1.5rem 0.75rem 3rem;
  }

  .item__body {
    flex-wrap: wrap;
  }

  .item__actions {
    width: 100%;
    justify-content: flex-end;
  }
}
'''

        def fill(text):
            return (
                text.replace("__NAME__", name)
                .replace("__PLURAL__", plural)
                .replace("__LIST__", functions["list"])
                .replace("__CREATE__", functions["create"])
                .replace("__UPDATE__", functions["update"])
                .replace("__DELETE__", functions["delete"])
            )

        files = {
            f"src/components/{name}Form.jsx": fill(form),
            f"src/components/{name}Item.jsx": fill(item),
            f"src/components/{name}List.jsx": fill(listing),
            "src/App.jsx": fill(app),
            "src/App.css": css,
        }
        self._write(destination, files)
        print(f"React {resource} application scaffold written.")

    @staticmethod
    def _vite_config(full_stack=False):
        if not full_stack:
            return '''import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({ plugins: [react()] });
'''
        return '''import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The Django API runs on port 8000 during local development. Proxying keeps
// the browser on one origin, so the generated backend needs no CORS package.
// VITE_API_PROXY_TARGET lets tooling proxy to a backend on another port.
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

    # -------------------------------------------------------------------- Docs
    def generate_docs(self, workspace, plan):
        """Write the README and a .gitignore that keep the output self-sufficient."""
        if plan.get("resources"):
            from agents.domain_generator import DomainTemplateGeneratorAgent
            from core.domain import contract_from_plan

            DomainTemplateGeneratorAgent(self.template_root).generate_docs(
                workspace, contract_from_plan(plan)
            )
            return
        resource = plan.get("resource", "item")
        name = class_name(resource)
        project_type = plan.get("project_type")
        frontend = project_type in {"frontend_only", "full_stack"}
        backend = project_type in {"api_only", "full_stack"}

        sections = [
            f"# {plan['project_name']}",
            "",
            f"Generated by AI Developer from the request: {plan['description']}",
            "",
        ]
        if backend:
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
                f"The API is served under `http://127.0.0.1:8000/api/{resource}/`.",
                "",
                "| Method | Path | Purpose |",
                "| --- | --- | --- |",
                f"| GET | `/api/{resource}/` | List {resource}s |",
                f"| POST | `/api/{resource}/` | Create a {resource} |",
                f"| GET | `/api/{resource}/{{id}}/` | Retrieve one {resource} |",
                f"| PUT / PATCH | `/api/{resource}/{{id}}/` | Update a {resource} |",
                f"| DELETE | `/api/{resource}/{{id}}/` | Delete a {resource} |",
                "",
                "Request and response fields: `id` (read only), `title`, `description`,",
                "`completed`, `created_at` (read only).",
                "",
                "Run the generated backend tests with:",
                "",
                "```bash",
                "python manage.py test",
                "```",
                "",
            ]
        if frontend:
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
            if backend:
                sections += [
                    "",
                    "Start the backend first: the dev server proxies `/api` requests to",
                    "`http://127.0.0.1:8000`, so both applications work on one origin.",
                    "Set `VITE_API_BASE` to point the built app at a different API URL.",
                    "Set `VITE_API_PROXY_TARGET` to proxy to a backend on another port.",
                ]
            sections += [
                "",
                "Production build:",
                "",
                "```bash",
                "npm run build",
                "```",
                "",
            ]
        if backend and frontend:
            sections += [
                "## Running both together",
                "",
                "1. Terminal 1: `cd backend && python -m pip install -r requirements.txt && python manage.py migrate && python manage.py runserver 8000`",
                "2. Terminal 2: `cd frontend && npm install && npm run dev`",
                "3. Open `http://127.0.0.1:5173`.",
                "",
            ]
        sections += [
            "## Notes",
            "",
            "- SQLite is used for local development; `db.sqlite3` is created by `migrate`.",
            "- The development settings use a placeholder `SECRET_KEY` and `DEBUG = True`.",
            "  Replace them before deploying this project anywhere.",
            "- No authentication, accounts or other features were added beyond the request.",
            "",
        ]
        self._write(workspace.root, {"README.md": "\n".join(sections)})
        self._write(
            workspace.root,
            {
                ".gitignore": "node_modules/\ndist/\n__pycache__/\n*.pyc\ndb.sqlite3\n.env\n",
            },
        )
