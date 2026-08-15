"""Deterministic contracts between planning, architecture, and generation."""

import re


SIMPLE_TODO_WORDS = {"todo", "task", "tasks"}
FORBIDDEN_SIMPLE_FEATURES = {
    "accounts", "account", "categories", "category", "authentication",
    "login", "register", "profile", "profiles", "settings", "payments",
    "notifications", "dashboard", "search",
}


def validate_plan(plan, user_request):
    if not isinstance(plan, dict):
        raise ValueError("Planner response must be a JSON object")
    name = str(plan.get("project_name", "")).strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,79}", name):
        raise ValueError("Planner returned an invalid project_name")
    for key in ("backend_tasks", "frontend_tasks"):
        if not isinstance(plan.get(key, []), list) or not all(isinstance(item, str) for item in plan.get(key, [])):
            raise ValueError(f"Planner field {key} must be a list of strings")
    # The canonical description is always the user's original request; a model
    # summary is not allowed to add implied product scope downstream.
    return {
        "project_name": name,
        "description": user_request.strip(),
        "backend_tasks": plan.get("backend_tasks", []),
        "frontend_tasks": plan.get("frontend_tasks", []),
    }


def minimal_architecture(plan):
    text = plan["description"].lower()
    is_todo = bool(SIMPLE_TODO_WORDS.intersection(re.findall(r"[a-z]+", text)))
    backend = ["todos"] if is_todo and any(word in text for word in ("django", "api", "backend", "rest")) else []
    frontend = ["Todo"] if is_todo and any(word in text for word in ("react", "frontend", "ui", "vite")) else []
    return {"project_name": plan["project_name"], "backend_apps": backend, "frontend_pages": frontend}


def validate_architecture(architecture, plan):
    """Reject name/scope drift and return a constrained architecture."""
    fallback = minimal_architecture(plan)
    if not isinstance(architecture, dict) or architecture.get("project_name") != plan["project_name"]:
        return fallback
    apps = architecture.get("backend_apps", [])
    pages = architecture.get("frontend_pages", [])
    if not all(isinstance(item, str) for item in apps + pages):
        return fallback
    requested_words = set(re.findall(r"[a-z]+", plan["description"].lower()))
    if SIMPLE_TODO_WORDS.intersection(requested_words):
        supplied_words = set(word.lower() for word in apps + pages)
        if supplied_words.intersection(FORBIDDEN_SIMPLE_FEATURES):
            return fallback
    return {
        "project_name": plan["project_name"],
        "backend_apps": apps,
        "frontend_pages": pages,
    }
