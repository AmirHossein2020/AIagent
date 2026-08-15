from pathlib import Path
import shutil


class TemplateGeneratorAgent:
    def __init__(self):
        self.template_root = Path("templates")

    def _copy(self, template_name, destination):
        source = self.template_root / template_name
        if not source.exists():
            raise FileNotFoundError(f"Template folder not found: {source}")
        shutil.copytree(source, destination, dirs_exist_ok=True)

    def generate(self, workspace):
        """Create a known-good, small Django REST Todo backend."""
        destination = workspace.root / "backend"
        self._copy("django", destination)
        files = {
            "config/settings.py": '''from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "development-only-secret"
DEBUG = True
ALLOWED_HOSTS = []
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "rest_framework", "apps.todos",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware", "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [], "APP_DIRS": True, "OPTIONS": {"context_processors": ["django.template.context_processors.request", "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]}}]
WSGI_APPLICATION = "config.wsgi.application"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = []
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
''',
            "config/urls.py": '''from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/todos/", include("apps.todos.urls")),
]
''',
            "apps/__init__.py": "",
            "apps/todos/__init__.py": "",
            "apps/todos/apps.py": '''from django.apps import AppConfig


class TodosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.todos"
''',
            "apps/todos/models.py": '''from django.db import models


class Todo(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
''',
            "apps/todos/serializers.py": '''from rest_framework import serializers
from .models import Todo


class TodoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Todo
        fields = ["id", "title", "description", "completed", "created_at"]
        read_only_fields = ["id", "created_at"]
''',
            "apps/todos/views.py": '''from rest_framework import viewsets
from .models import Todo
from .serializers import TodoSerializer


class TodoViewSet(viewsets.ModelViewSet):
    queryset = Todo.objects.order_by("-created_at")
    serializer_class = TodoSerializer
''',
            "apps/todos/urls.py": '''from rest_framework.routers import DefaultRouter
from .views import TodoViewSet

router = DefaultRouter()
router.register("", TodoViewSet, basename="todo")

urlpatterns = router.urls
''',
        }
        for relative_path, content in files.items():
            path = destination / relative_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        print("Django Todo template copied.")

    def generate_react(self, workspace):
        destination = workspace.root / "frontend"
        self._copy("react", destination)
        files = {
            "src/components/TodoForm.jsx": '''import { useState } from "react";

export default function TodoForm({ onAdd }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");

  function submit(event) {
    event.preventDefault();
    if (!title.trim()) return;
    onAdd({ title: title.trim(), description: description.trim() });
    setTitle("");
    setDescription("");
  }

  return <form onSubmit={submit}><input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Title" /><input value={description} onChange={(event) => setDescription(event.target.value)} placeholder="Description" /><button type="submit">Add</button></form>;
}
''',
            "src/components/TodoList.jsx": '''import TodoItem from "./TodoItem.jsx";

export default function TodoList({ todos, onDelete }) {
  if (!todos.length) return <p>No todos yet.</p>;
  return <ul>{todos.map((todo) => <TodoItem key={todo.id} todo={todo} onDelete={onDelete} />)}</ul>;
}
''',
            "src/components/TodoItem.jsx": '''export default function TodoItem({ todo, onDelete }) {
  return <li>{todo.title}{todo.description ? ` — ${todo.description}` : ""} <button type="button" onClick={() => onDelete(todo.id)}>Delete</button></li>;
}
''',
        }
        for relative_path, content in files.items():
            path = destination / relative_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        print("React template copied.")
