"""Validated, multi-resource domain contract shared by every pipeline stage.

The planner proposes resources, the architect names their apps and frontend
surface, and this module turns both into one immutable contract that the
generators, the validator and the runtime smoke tester all consume. Nothing
here knows about Todo, notes, shopping or inventory: the only knowledge is
field types, relationships and naming rules.
"""

from dataclasses import dataclass, field
import keyword
import re


class DomainContractError(ValueError):
    """The planned domain is malformed, incomplete or out of scope."""


class ArchitectureContractError(ValueError):
    """The architecture response violates the planned domain."""


SCALAR_TYPES = {"str", "text", "int", "float", "decimal", "bool", "date", "datetime"}
RELATIONS = {"", "fk", "m2m"}
ON_DELETE_CHOICES = {"CASCADE", "PROTECT", "SET_NULL", "DO_NOTHING"}
MAX_RESOURCES = 8
MAX_FIELDS = 16
RESERVED_FIELD_NAMES = {"id", "pk", "created_at"}
NAME_RE = re.compile(r"^[a-z][a-z0-9_]{0,39}$")

# Features that must never appear unless the request asks for them.
FORBIDDEN_FEATURES = {
    "authentication", "auth", "login", "logout", "register", "signup",
    "sign_up", "password", "payment", "payments", "stripe", "paypal",
    "dashboard", "notification", "notifications", "swagger", "openapi",
    "postman", "analytics", "chat", "profile", "profiles", "permissions",
    "permission", "admin_panel",
}
THIRD_PARTY_UI = ("axios", "react router", "react-router", "material-ui", "mui", "redux", "bootstrap", "tailwind")


def snake(text):
    return re.sub(r"[^a-z0-9_]", "", re.sub(r"(?<!^)(?=[A-Z])", "_", str(text)).lower())


def singular(text):
    word = snake(text)
    if word.endswith("ies") and len(word) > 3:
        return word[:-3] + "y"
    if word.endswith(("sses", "shes", "ches", "xes", "zes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def plural_name(word):
    word = snake(word)
    if word.endswith("s"):
        return word
    if word.endswith("y") and len(word) > 1:
        return word[:-1] + "ies"
    return word + "s"


def class_name(resource):
    return "".join(part.capitalize() for part in snake(resource).split("_") if part) or "Item"


@dataclass
class FieldSpec:
    name: str
    type: str = "str"
    required: bool = False
    default: object = None
    max_length: int = 200
    choices: list = field(default_factory=list)
    relation: str = ""
    related_to: str = ""
    on_delete: str = "CASCADE"

    @property
    def writable(self):
        return self.name not in RESERVED_FIELD_NAMES

    def to_dict(self):
        data = {
            "name": self.name,
            "type": self.type,
            "required": self.required,
        }
        if self.default is not None:
            data["default"] = self.default
        if self.type == "str" and self.max_length != 200:
            data["max_length"] = self.max_length
        if self.choices:
            data["choices"] = list(self.choices)
        if self.relation:
            data["relation"] = self.relation
            data["related_to"] = self.related_to
            data["on_delete"] = self.on_delete
        return data


@dataclass
class ResourceSpec:
    name: str
    fields: list
    api_path: str = ""
    page: str = ""
    components: list = field(default_factory=list)

    def __post_init__(self):
        self.name = snake(self.name)
        self.api_path = self.api_path or plural_name(self.name)

    @property
    def model(self):
        return class_name(self.name)

    @property
    def page_name(self):
        return self.page or f"{self.model}Page"

    @property
    def component_names(self):
        return list(self.components) or [
            f"{self.model}Form",
            f"{self.model}List",
            f"{self.model}Item",
        ]

    def to_dict(self):
        return {
            "name": self.name,
            "api_path": self.api_path,
            "page": self.page,
            "components": list(self.components),
            "fields": [spec.to_dict() for spec in self.fields],
        }


@dataclass
class DomainContract:
    project_name: str
    project_type: str
    resources: list

    @property
    def backend(self):
        return self.project_type in {"api_only", "full_stack"}

    @property
    def frontend(self):
        return self.project_type in {"frontend_only", "full_stack"}

    @property
    def resource(self):
        # A reconstructed website can have zero database resources; only the
        # website path builds such a contract (see contract_from_plan).
        return self.resources[0].name if self.resources else ""

    def get(self, name):
        wanted = snake(name)
        for resource in self.resources:
            if resource.name == wanted:
                return resource
        raise DomainContractError(f"unknown resource '{name}'")

    def names(self):
        return [resource.name for resource in self.resources]

    def fields_of(self, name):
        return self.get(name).fields

    def to_plan(self):
        return [resource.to_dict() for resource in self.resources]


# --------------------------------------------------------------- validation
def _fail(message):
    raise DomainContractError(message)


FIELD_KEYS = {
    "name", "type", "required", "default", "max_length", "choices",
    "relation", "related_to", "related_resource", "references", "target",
    "on_delete",
}


def _validate_field(raw, index, resource_name, declared):
    if not isinstance(raw, dict):
        _fail(f"resource '{resource_name}' field #{index + 1} must be an object")
    name = str(raw.get("name", "")).strip()
    # Unknown keys are almost always misspellings (`requried`, `defaultt`) and
    # would silently change the meaning of the field, so they are rejected.
    unknown = sorted(set(raw) - FIELD_KEYS)
    if unknown:
        _fail(
            f"resource '{resource_name}' field '{name or '<empty>'}' has unknown key(s): "
            + ", ".join(unknown)
        )
    if not NAME_RE.match(name):
        _fail(f"resource '{resource_name}' field '{name or '<empty>'}' must be a snake_case name")
    if keyword.iskeyword(name) or keyword.issoftkeyword(name):
        _fail(f"resource '{resource_name}' field '{name}' is a Python keyword")
    if name in RESERVED_FIELD_NAMES:
        _fail(f"resource '{resource_name}' may not declare the reserved field '{name}'")
    field_type = str(raw.get("type", "str")).strip().lower()
    relation = str(raw.get("relation", "") or "").strip().lower()
    # Planners commonly write the relationship as the field type itself
    # ("type": "fk"), so accept that spelling instead of rejecting the plan.
    relation_aliases = {
        "fk": "fk", "foreignkey": "fk", "foreign_key": "fk", "manytoone": "fk",
        "m2m": "m2m", "manytomany": "m2m", "many_to_many": "m2m",
    }
    if field_type in relation_aliases:
        relation = relation or relation_aliases[field_type]
        field_type = "int"
    if relation in relation_aliases:
        relation = relation_aliases[relation]
    if field_type not in SCALAR_TYPES:
        _fail(f"resource '{resource_name}' field '{name}' has unsupported type '{field_type}'")
    if relation not in RELATIONS:
        _fail(f"resource '{resource_name}' field '{name}' has unsupported relation '{relation}'")
    related_to = snake(
        raw.get("related_to")
        or raw.get("related_resource")
        or raw.get("references")
        or raw.get("target")
        or ""
    )
    if relation and related_to not in declared:
        _fail(
            f"resource '{resource_name}' field '{name}' relates to unknown resource "
            f"'{related_to or '<empty>'}'; declared resources: {', '.join(sorted(declared))}"
        )
    if relation and related_to == resource_name and relation == "fk":
        _fail(f"resource '{resource_name}' may not declare a self-referencing foreign key")
    on_delete = str(raw.get("on_delete", "CASCADE")).upper()
    if on_delete not in ON_DELETE_CHOICES:
        _fail(f"resource '{resource_name}' field '{name}' has unsupported on_delete '{on_delete}'")
    required = bool(raw.get("required", False))
    default = raw.get("default", None)
    if required and default is not None:
        # "required" means the client must always send the value, which cannot
        # coexist with a database default. Required wins so the generated
        # serializer and its tests agree.
        default = None
    max_length = raw.get("max_length", 200)
    try:
        max_length = int(max_length)
    except (TypeError, ValueError):
        _fail(f"resource '{resource_name}' field '{name}' has a non-numeric max_length")
    if not 1 <= max_length <= 500:
        _fail(f"resource '{resource_name}' field '{name}' max_length must be between 1 and 500")
    choices = raw.get("choices") or []
    if not isinstance(choices, list) or len(choices) > 20:
        _fail(f"resource '{resource_name}' field '{name}' choices must be a list of at most 20 values")
    for choice in choices:
        if not isinstance(choice, (str, int, float, bool)):
            _fail(f"resource '{resource_name}' field '{name}' choices must be scalar values")
    if choices and field_type not in {"str", "int"}:
        _fail(f"resource '{resource_name}' field '{name}' may only use choices with str or int fields")
    if default is not None and relation:
        _fail(f"resource '{resource_name}' field '{name}' is a relationship and cannot have a default")
    if default is not None:
        expected = {
            "str": str, "text": str, "int": int, "float": (int, float),
            "decimal": (int, float, str), "bool": bool,
            "date": str, "datetime": str,
        }[field_type]
        if isinstance(default, bool) and field_type != "bool":
            _fail(f"resource '{resource_name}' field '{name}' default does not match type '{field_type}'")
        if not isinstance(default, expected):
            _fail(f"resource '{resource_name}' field '{name}' default does not match type '{field_type}'")
    return FieldSpec(
        name=name,
        type=field_type,
        required=required,
        default=default,
        max_length=max_length,
        choices=[str(choice) for choice in choices],
        relation=relation,
        related_to=related_to,
        on_delete=on_delete,
    )


def validate_resources(raw_resources, request=""):
    """Validate a planner/architect resource list into ResourceSpec objects."""
    if not isinstance(raw_resources, list) or not raw_resources:
        _fail("the plan must declare at least one domain resource")
    if len(raw_resources) > MAX_RESOURCES:
        _fail(f"the plan may declare at most {MAX_RESOURCES} resources")
    declared = set()
    for index, raw in enumerate(raw_resources):
        if not isinstance(raw, dict):
            _fail(f"resource #{index + 1} must be an object")
        name = snake(raw.get("name", ""))
        if not NAME_RE.match(name):
            _fail(f"resource '{raw.get('name') or '<empty>'}' must be a snake_case name")
        if name in declared:
            _fail(f"resource '{name}' is declared twice")
        if name in FORBIDDEN_FEATURES and name not in request.lower():
            _fail(f"resource '{name}' adds a feature the request did not ask for")
        declared.add(name)

    request_words = set(re.findall(r"[a-z]+", (request or "").lower()))
    resources = []
    for raw in raw_resources:
        name = snake(raw.get("name"))
        raw_fields = raw.get("fields")
        if not isinstance(raw_fields, list) or not raw_fields:
            _fail(f"resource '{name}' must declare at least one field")
        if len(raw_fields) > MAX_FIELDS:
            _fail(f"resource '{name}' may declare at most {MAX_FIELDS} fields")
        fields = []
        seen = set()
        for index, raw_field in enumerate(raw_fields):
            spec = _validate_field(raw_field, index, name, declared)
            if spec.name in seen:
                _fail(f"resource '{name}' declares field '{spec.name}' twice")
            if spec.name in FORBIDDEN_FEATURES and not request_words.intersection({spec.name}):
                _fail(f"resource '{name}' field '{spec.name}' adds a feature the request did not ask for")
            seen.add(spec.name)
            fields.append(spec)
        resources.append(ResourceSpec(name=name, fields=fields))
    _reject_cycles(resources)
    return resources


def _reject_cycles(resources):
    graph = {resource.name: [] for resource in resources}
    for resource in resources:
        for spec in resource.fields:
            if spec.relation == "fk":
                graph[resource.name].append(spec.related_to)

    visiting, done = set(), set()

    def visit(node, trail):
        if node in done:
            return
        if node in visiting:
            _fail("foreign keys form a cycle: " + " -> ".join(trail + [node]))
        visiting.add(node)
        for child in graph.get(node, []):
            visit(child, trail + [node])
        visiting.discard(node)
        done.add(node)

    for resource in graph:
        visit(resource, [])


def default_resources(request, resource):
    """Deterministic fallback for plans without an explicit resource contract.

    The task/completion pair is only used when the request itself is about
    tasks, so a non-task domain never inherits todo fields by accident.
    """
    words = set(re.findall(r"[a-z]+", (request or "").lower()))
    fields = [{"name": "title", "type": "str", "required": True}]
    if {"task", "tasks", "todo", "todos", "to-do"}.intersection(words):
        fields += [
            {"name": "description", "type": "text"},
            {"name": "completed", "type": "bool", "default": False},
        ]
    return validate_resources([{"name": resource, "fields": fields}], request)


def contract_from_plan(plan):
    if not isinstance(plan, dict):
        raise DomainContractError("plan must be a dictionary")
    raw = plan.get("resources")
    project_type = plan.get("project_type", "full_stack")
    if raw:
        resources = validate_resources(raw, plan.get("description", ""))
    elif project_type == "frontend_only" and plan.get("scaffold") == "static":
        # A WebsitePlan describes a site whose pages are content, not records, so
        # a frontend-only reconstruction may legitimately declare no resource.
        # The opt-in is explicit (``scaffold == "static"``), which the prose
        # planner never emits: its plans either carry resources or are labelled
        # "crud"/"minimal". Natural-language generation is therefore unchanged.
        resources = []
    else:
        resources = default_resources(plan.get("description", ""), plan.get("resource", "item"))
    if project_type == "api_only":
        resources = [
            ResourceSpec(
                name=resource.name,
                fields=resource.fields,
                api_path=resource.api_path,
            )
            for resource in resources
        ]
    return DomainContract(
        project_name=plan.get("project_name", "Generated Project"),
        project_type=project_type,
        resources=resources,
    )


def normalize_app_name(value):
    text = snake(value)
    if text.endswith("_api") or text.endswith("_app"):
        text = text.rsplit("_", 1)[0]
    return singular(text)


def bind_architecture(contract, architecture):
    """Merge architect naming into the contract, rejecting added subsystems.

    The architect refines naming; it may not invent resources, pages or
    components that the plan did not request.
    """
    if not isinstance(architecture, dict):
        raise ArchitectureContractError("Architecture must be a JSON object")
    expected = set(contract.names())
    provided_apps = [normalize_app_name(app) for app in architecture.get("backend_apps", [])]
    if contract.backend:
        if set(provided_apps) != expected:
            raise ArchitectureContractError(
                "Architecture backend_apps must be exactly the planned resources "
                f"({', '.join(sorted(expected))}); got {provided_apps or 'nothing'}"
            )
    elif provided_apps:
        raise ArchitectureContractError("frontend_only projects cannot declare backend_apps")

    pages = [str(name) for name in architecture.get("frontend_pages", [])]
    components = [str(name) for name in architecture.get("frontend_components", [])]
    model_keys = {_name_key(resource.model) for resource in contract.resources}

    # A name belongs to a planned resource only when a normalized model name is
    # a prefix of it (`orderitem` owns `OrderItemItem`, `order` does not).
    extras = [
        name for name in pages + components
        if not any(_name_key(name).startswith(key) for key in model_keys)
    ]
    if extras:
        raise ArchitectureContractError(
            "Architecture added frontend surface outside the planned resources: "
            + ", ".join(sorted(extras)[:6])
        )

    for resource in contract.resources:
        model_key = _name_key(resource.model)
        # Exact, normalized matches only: a substring test would let `order`
        # capture `order_item`'s components (and silently drop a file).
        page = next((name for name in pages if _name_key(name) == model_key + "page"), None)
        resource.page = page or f"{resource.model}Page"
        merged = []
        for suffix in ("form", "list", "item"):
            default = f"{resource.model}{suffix.capitalize()}"
            match = next((name for name in components if _name_key(name) == model_key + suffix), None)
            merged.append(match or default)
        resource.components = merged
    _reject_duplicate_surface(contract)
    return contract


def _name_key(value):
    """Normalize a resource/page/component name for exact comparison."""
    return "".join(character for character in str(value).lower() if character.isalnum())


def _reject_duplicate_surface(contract):
    """Two resources may not share a page or component name."""
    owners = {}
    problems = []
    for resource in contract.resources:
        for name in [resource.page_name, *resource.component_names]:
            key = _name_key(name)
            if key in owners and owners[key] != resource.name:
                problems.append(f"{name} is claimed by both {owners[key]} and {resource.name}")
            owners[key] = resource.name
    if problems:
        raise ArchitectureContractError(
            "Architecture frontend names collide: " + "; ".join(sorted(problems)[:6])
        )


def dropped_scope(tasks, request):
    """Split tasks into kept and out-of-scope entries for the given request."""
    text = (request or "").lower()
    kept, dropped = [], []
    for task in tasks or []:
        lowered = str(task).lower()
        forbidden = [token for token in FORBIDDEN_FEATURES if token in lowered and token not in text]
        third_party = [name for name in THIRD_PARTY_UI if name in lowered]
        if forbidden or third_party:
            dropped.append(str(task))
        else:
            kept.append(str(task))
    return kept, dropped
