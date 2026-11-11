"""Deterministic contracts between planning, architecture, and generation."""

import re

from core.domain import (
    ArchitectureContractError,
    DomainContractError,
    default_resources,
    dropped_scope,
    snake as snake_name,
    validate_resources,
)


SIMPLE_TODO_WORDS = {"todo", "task", "tasks"}
FORBIDDEN_SIMPLE_FEATURES = {"accounts", "account", "categories", "category", "authentication", "login", "register", "profile", "profiles", "settings", "payments", "notifications", "dashboard", "search"}
SOURCE_MARKERS = ("import ", "from ", "function ", "class ", "=>", "<", ";", "{", "}")


# ArchitectureContractError is imported from core.domain (one class, one
# identity) so `except ArchitectureContractError` behaves the same everywhere.


# Whole words only: a substring test would read "build" or "quick" as "ui"
# and wrongly route an API-only request through the frontend generator.
FRONTEND_WORDS = (
    "react", "reactjs", "frontend", "front-end", "vite", "vue", "vuejs",
    "svelte", "angular", "ui", "webpage", "web", "website", "spa",
)
BACKEND_WORDS = ("django", "drf", "api", "backend", "back-end", "fastapi", "flask")
FRONTEND_PHRASES = ("rest api client", "web app", "web page", "single page")


def _matches(text: str, words, phrases=()) -> bool:
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words) or any(phrase in text for phrase in phrases)


def classify_project_type(request: str) -> str:
    text = request.lower()
    frontend = _matches(text, FRONTEND_WORDS, FRONTEND_PHRASES)
    backend = _matches(text, BACKEND_WORDS)
    if backend and frontend:
        return "full_stack"
    if backend:
        return "api_only"
    if frontend:
        return "frontend_only"
    return "full_stack"


def infer_resource(request: str) -> str:
    words = re.findall(r"[a-zA-Z]+", request.lower())
    ignored = {
        "create", "simple", "a", "an", "application", "app", "using", "django",
        "rest", "api", "react", "and", "frontend", "backend", "interface", "with",
        "hardcoded", "data", "the", "users", "user", "can", "should", "must", "list",
        "keep", "project", "minimal", "not", "do", "add", "update", "complete",
        "delete", "edit", "basic", "small", "new",
    }
    for word in words:
        if word not in ignored:
            return re.sub(r"[^a-z0-9_]", "", word).rstrip("s") or "item"
    return "item"


CRUD_RESOURCES = {
    "todo", "task", "item", "note", "bookmark", "contact", "record", "entry",
    "post", "recipe", "event", "expense", "movie", "book", "habit",
}


def wants_crud_scaffold(project_type: str, resource: str, request: str) -> bool:
    """Decide whether the generated frontend is a CRUD surface or a static page."""
    if project_type == "full_stack":
        return True
    words = set(re.findall(r"[a-z]+", (request or "").lower()))
    return resource in CRUD_RESOURCES or bool(CRUD_RESOURCES.intersection(words))


def class_name(resource: str) -> str:
    return "".join(part.capitalize() for part in str(resource).split("_") if part) or "Item"


def plural_name(resource: str) -> str:
    word = str(resource)
    if word.endswith("s"):
        return word
    if word.endswith("y"):
        return word[:-1] + "ies"
    return word + "s"


def pascal(text: str) -> str:
    """cart_items -> CartItems, so multi-word resources keep valid JS names."""
    return "".join(part.capitalize() for part in str(text).split("_") if part) or "Item"


def api_names(resource: str):
    """Single source of truth for frontend API helper names and paths."""
    name = class_name(resource)
    return {
        "list": f"list{pascal(plural_name(resource))}",
        "create": f"create{name}",
        "update": f"update{name}",
        "delete": f"delete{name}",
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
    project_type = classify_project_type(user_request)
    resource = infer_resource(user_request)
    try:
        if plan.get("resources"):
            resources = validate_resources(plan["resources"], user_request)
            missing = uncovered_request_entities(user_request, resources)
            if missing:
                raise ValueError(
                    "Planner plan does not cover entities named in the request: "
                    + ", ".join(missing)
                    + f"; planned resources: {', '.join(item.name for item in resources)}"
                )
        else:
            resources = default_resources(user_request, resource)
    except DomainContractError as error:
        raise ValueError(f"Planner returned an invalid domain contract: {error}") from error
    backend_tasks, dropped_backend = dropped_scope(plan.get("backend_tasks", []), user_request)
    frontend_tasks, dropped_frontend = dropped_scope(plan.get("frontend_tasks", []), user_request)
    if project_type == "api_only":
        frontend_tasks = []
    return {
        "project_name": name,
        "description": user_request.strip(),
        "project_type": project_type,
        "resource": resources[0].name,
        # False means the domain was inferred from the request because the
        # planner returned no resource contract; success is then only partial.
        "domain_planned": bool(plan.get("resources")),
        "resources": [item.to_dict() for item in resources],
        "dropped_scope": dropped_backend + dropped_frontend,
        "scaffold": "crud" if wants_crud_scaffold(project_type, resource, user_request) else "minimal",
        "backend_tasks": backend_tasks,
        "frontend_tasks": frontend_tasks,
    }


# Plural nouns that are never domain entities in a request: pipeline words,
# generic container words, and verbs written in the third person.
NON_ENTITY_PLURALS = {
    "applications", "systems", "tools", "features", "records", "fields",
    "types", "values", "options", "details", "dates", "times", "status",
    "statuses", "states", "settings", "users", "resources", "tests", "errors", "changes",
    "updates", "entries", "results", "lists", "tracks", "manages", "contains",
    "stores", "allows", "includes", "provides", "needs", "works", "looks",
    "places", "receive", "enrol", "borrows", "belongs", "todo", "todos",
}


def _singular(word):
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if not word.endswith("s") or word.endswith("ss"):
        return word
    if word.endswith("uses") or word.endswith(("sses", "xes", "zes", "ches", "shes")):
        return word[:-2]
    return word[:-1]


def requested_entities(request):
    """Plural nouns the request names, e.g. "books have authors" -> [book, author].

    Only plurals count: singular nouns are too often adjectives ("payment
    method") to be reliable evidence of a missing resource.
    """
    found = []
    for token in re.findall(r"[a-z][a-z0-9]*", (request or "").lower()):
        if len(token) < 4 or token in NON_ENTITY_PLURALS:
            continue
        singular = _singular(token)
        if singular == token or singular in NON_ENTITY_PLURALS:
            continue
        if singular not in found:
            found.append(singular)
    return found


def _covered_tokens(resources):
    tokens = set()
    for resource in resources:
        words = f"{resource.name} {resource.model} {resource.api_path}"
        tokens.update(re.findall(r"[a-z]+|(?<=[a-z])[A-Z][a-z]*", words.replace("_", " ")))
        tokens.update(word.lower() for word in re.findall(r"[A-Za-z][a-z]*", resource.model))
        for spec in resource.fields:
            tokens.update(part for part in spec.name.lower().split("_") if part)
            if spec.related_to:
                tokens.update(part for part in spec.related_to.lower().split("_") if part)
    return {token.lower() for token in tokens}


def uncovered_request_entities(request, resources):
    """Entities the request names that no planned resource or field covers.

    This is a lexical check, not semantic understanding: a planner that uses a
    synonym ("employees" for `staff_member`) would be reported. That is the
    documented limitation of request-to-plan conformance.
    """
    covered = _covered_tokens(resources)
    missing = []
    for entity in requested_entities(request):
        if entity in covered or (entity + "s") in covered:
            continue
        missing.append(entity)
    return missing


def minimal_architecture(plan):
    backend = [plan["resource"]] if plan["project_type"] in {"api_only", "full_stack"} else []
    frontend = [f"{plan['resource'].title()}Page"] if plan["project_type"] in {"frontend_only", "full_stack"} else []
    components = [f"{plan['resource'].title()}List", f"{plan['resource'].title()}Item"] if frontend else []
    return {"project_name": plan["project_name"], "backend_apps": backend, "frontend_pages": frontend, "frontend_components": components}


def _validate_string_list(architecture, field):
    value = architecture.get(field, [])
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        raise ArchitectureContractError(f"Architecture validation failed: {field} must be a list of strings.")
    for item in value:
        if any(marker in item for marker in SOURCE_MARKERS):
            raise ArchitectureContractError(f"Architecture validation failed: {field} must contain metadata, not source code.")
    return value


def validate_architecture(architecture, plan):
    """Strictly validate architecture metadata; never coerce malformed output."""
    if not isinstance(architecture, dict):
        raise ArchitectureContractError("Architecture validation failed: response must be a JSON object.")
    if architecture.get("project_name") != plan["project_name"]:
        raise ArchitectureContractError("Architecture validation failed: project_name must match the Planner project_name.")
    apps = _validate_string_list(architecture, "backend_apps")
    pages = _validate_string_list(architecture, "frontend_pages")
    _validate_string_list(architecture, "frontend_components")
    project_type = plan["project_type"]
    planned = [snake_name(item["name"]) for item in plan.get("resources", [])]
    if planned and project_type in {"api_only", "full_stack"}:
        provided = {snake_name(app) for app in apps}
        missing = [name for name in planned if name not in provided and name + "s" not in provided]
        if missing:
            raise ArchitectureContractError(
                "Architecture validation failed: backend_apps must cover the planned resources "
                f"({', '.join(planned)}); missing {', '.join(missing)}."
            )
    if project_type == "api_only" and pages:
        raise ArchitectureContractError("Architecture validation failed: api_only projects cannot contain frontend_pages.")
    if project_type == "frontend_only" and apps:
        raise ArchitectureContractError("Architecture validation failed: frontend_only projects cannot contain backend_apps.")
    if project_type == "frontend_only" and plan.get("frontend_tasks") and not pages:
        raise ArchitectureContractError("Architecture validation failed: frontend_pages cannot be empty when frontend_tasks exist.")
    if project_type == "api_only" and plan.get("backend_tasks") and not apps:
        raise ArchitectureContractError("Architecture validation failed: backend_apps cannot be empty when backend_tasks exist.")
    if project_type == "full_stack" and ((plan.get("backend_tasks") and not apps) or (plan.get("frontend_tasks") and not pages)):
        raise ArchitectureContractError("Architecture validation failed: full_stack projects require structures for planned backend and frontend work.")
    requested_words = set(re.findall(r"[a-z]+", plan["description"].lower()))
    if SIMPLE_TODO_WORDS.intersection(requested_words):
        supplied_words = {word.lower() for word in apps + pages}
        if supplied_words.intersection(FORBIDDEN_SIMPLE_FEATURES):
            raise ArchitectureContractError("Architecture validation failed: architecture added features outside the requested scope.")
    return {"project_name": plan["project_name"], "backend_apps": apps, "frontend_pages": pages, "frontend_components": architecture.get("frontend_components", [])}
