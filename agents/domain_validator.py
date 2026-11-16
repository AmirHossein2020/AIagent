"""Plan-to-output conformance checks for a validated domain contract.

Static build validation proves the project compiles; this module proves it
implements the approved domain. It compares generated source with the contract,
so a generic CRUD application can no longer pass as a shopping or inventory
system.
"""

from pathlib import Path
import re

from core.domain import plural_name
from core.project_contract import api_names

MODEL_LINE = re.compile(r"^\s{4}([a-z_][a-z0-9_]*)\s*=\s*models\.(\w+)\((.*)\)\s*$")
TYPE_TO_MODEL = {
    "str": "CharField",
    "text": "TextField",
    "int": "IntegerField",
    "float": "FloatField",
    "decimal": "DecimalField",
    "bool": "BooleanField",
    "date": "DateField",
    "datetime": "DateTimeField",
    "fk": "ForeignKey",
    "m2m": "ManyToManyField",
}


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def _model_fields(source):
    fields = {}
    for line in source.splitlines():
        match = MODEL_LINE.match(line)
        if match:
            fields[match.group(1)] = (match.group(2), match.group(3))
    return fields


def _serializer_fields(source):
    match = re.search(r"fields\s*=\s*\[(.*?)\]", source, re.S)
    return re.findall(r"""["']([A-Za-z0-9_]+)["']""", match.group(1)) if match else []


def expected_field_type(field):
    return "fk" if field.relation == "fk" else ("m2m" if field.relation == "m2m" else field.type)


def validate_domain_conformance(project_root, contract, areas=("backend", "frontend")):
    """Return every way the generated project deviates from the contract."""
    root = Path(project_root)
    areas = set(areas)
    errors = []
    backend = root / "backend"
    frontend = root / "frontend"
    check_frontend = "frontend" in areas and contract.frontend

    if "backend" in areas:
        _validate_backend(errors, contract, backend)
    if check_frontend:
        _validate_frontend(errors, contract, frontend)
    _reject_unrequested_fields(errors, contract, backend, frontend, check_frontend)
    return errors


def _validate_backend(errors, contract, backend):
    for resource in contract.resources:
        app = backend / "apps" / resource.name
        if not app.is_dir():
            errors.append(f"missing backend app for resource '{resource.name}'")
            continue
        models_source = _read(app / "models.py")
        if not re.search(rf"class\s+{resource.model}\s*\(\s*models\.Model\s*\)", models_source):
            errors.append(f"{resource.name}: models.py does not define {resource.model}(models.Model)")
        model_fields = _model_fields(models_source)
        for field in resource.fields:
            if field.name not in model_fields:
                errors.append(f"{resource.name}: model is missing field '{field.name}'")
                continue
            model_class, args = model_fields[field.name]
            expected = TYPE_TO_MODEL[expected_field_type(field)]
            if model_class != expected:
                errors.append(
                    f"{resource.name}: field '{field.name}' is {model_class}, expected {expected} "
                    f"for type '{expected_field_type(field)}'"
                )
            if field.relation == "fk":
                related = contract.get(field.related_to)
                if related.name not in args or related.model not in args:
                    errors.append(
                        f"{resource.name}: foreign key '{field.name}' does not reference "
                        f"{related.name}.{related.model}"
                    )
            if field.choices and "choices=" not in args:
                errors.append(f"{resource.name}: field '{field.name}' is missing its choices")
        extra = set(model_fields) - {field.name for field in resource.fields} - {"created_at"}
        if extra:
            errors.append(f"{resource.name}: undeclared model fields {sorted(extra)}")

        serializer_source = _read(app / "serializers.py")
        if not serializer_source:
            errors.append(f"{resource.name}: serializers.py is missing")
        else:
            declared = _serializer_fields(serializer_source)
            for field in resource.fields:
                if field.name not in declared:
                    errors.append(f"{resource.name}: serializer is missing field '{field.name}'")
            if "created_at" not in declared:
                errors.append(f"{resource.name}: serializer must expose read-only 'created_at'")
            if not re.search(
                rf"class\s+{resource.model}Serializer\s*\(\s*serializers\.ModelSerializer\s*\)",
                serializer_source,
            ):
                errors.append(f"{resource.name}: {resource.model}Serializer is missing")
            for child in contract.resources:
                if any(f.relation == "fk" and f.related_to == resource.name for f in child.fields):
                    if plural_name(child.name) not in serializer_source or f"{child.model}Serializer" not in serializer_source:
                        errors.append(
                            f"{resource.name}: serializer does not expose related {child.model} records"
                        )

        if "router.register" not in _read(app / "urls.py"):
            errors.append(f"{resource.name}: urls.py does not register a viewset")
        if f'api/{resource.api_path}/' not in _read(backend / "config" / "urls.py"):
            errors.append(f"{resource.name}: config/urls.py does not expose /api/{resource.api_path}/")
        if not re.search(rf"class\s+{resource.model}ViewSet\s*\(\s*viewsets\.ModelViewSet\s*\)", _read(app / "views.py")):
            errors.append(f"{resource.name}: views.py does not define {resource.model}ViewSet")
        migration = app / "migrations" / "0001_initial.py"
        if not migration.exists():
            errors.append(f"{resource.name}: migrations/0001_initial.py is missing")
        elif f'name="{resource.model}"' not in _read(migration):
            errors.append(f"{resource.name}: initial migration does not create {resource.model}")


def _check_api_usage(errors, app_source, api_source):
    """An import that api.js does not export breaks the production build."""
    exported = set(
        re.findall(r"export\s+(?:async\s+)?(?:function|const|let|class)\s+([A-Za-z_$][\w$]*)", api_source)
    )
    if re.search(r"export\s+default", api_source):
        exported.add("default")
    # One statement at a time: a lazy match that could cross a semicolon would
    # swallow earlier imports such as `import { useEffect } from "react";`.
    for statement in re.finditer(
        r"(?:^|;|\n)\s*import\s+([^;]*?)\s+from\s+[\"']\.\/api\.js[\"']", app_source
    ):
        clause = statement.group(1)
        braced = re.search(r"\{([^}]*)\}", clause)
        if braced:
            for part in [item.strip() for item in braced.group(1).split(",") if item.strip()]:
                name = part.split(" as ")[-1].strip()
                if name and name not in exported:
                    errors.append(
                        f"frontend/src/App.jsx imports {name} from ./api.js, which does not export it"
                    )
        default = re.sub(r"\{[^}]*\}", "", clause).strip().strip(",").strip()
        if default and "default" not in exported:
            errors.append(
                "frontend/src/App.jsx default-imports ./api.js, which only provides named exports"
            )
    _check_update_handlers(errors, app_source)


def _check_update_handlers(errors, app_source):
    """`onUpdate` is called with (record, changes) by every item component.

    A handler that declares a single parameter silently drops the changes, so
    an edit re-sends the unchanged record and the user's input is lost.
    """
    for prop in re.findall(r"onUpdate=\{\{?\s*([A-Za-z_$][\w$]*)\s*\}?\}", app_source):
        declaration = re.search(
            rf"(?:function\s+{re.escape(prop)}\s*\(|(?:const|let|var)\s+{re.escape(prop)}\s*=\s*(?:async\s*)?)\(?([^)=\n]*)\)?",
            app_source,
        )
        if declaration is None:
            continue
        parameters = [part for part in declaration.group(1).split(",") if part.strip()]
        if len(parameters) < 2:
            errors.append(
                f"frontend/src/App.jsx: {prop} ignores the changed values (onUpdate passes record, changes)"
            )


def _check_crud_controller(errors, frontend, app_source):
    """Record state, identity and mutations belong to the generated controller.

    The controller resolves the canonical id, replaces the matching record from
    the server response and removes only the deleted record. An App.jsx that
    keeps its own records state, or calls the API helpers itself, re-introduces
    the callback mismatch where a record is compared with an id.
    """
    source_dir = frontend / "src"
    identity_source = _read(source_dir / "recordIdentity.js")
    controller_source = _read(source_dir / "crud.js")
    if not controller_source:
        return
    for helper in ("recordId", "sameRecord", "mergeRecord", "removeRecord", "requireRecordId"):
        if f"function {helper}" not in identity_source:
            errors.append(f"frontend/src/recordIdentity.js is missing {helper}()")
    if "export function useResources" not in controller_source:
        errors.append("frontend/src/crud.js does not export useResources()")
    if "mergeRecord(" not in controller_source:
        errors.append("frontend/src/crud.js does not reconcile the updated record")
    if "removeRecord(" not in controller_source:
        errors.append("frontend/src/crud.js does not remove the deleted record")
    if not app_source:
        return
    if "./crud.js" not in app_source or "useResources" not in app_source:
        errors.append(
            "frontend/src/App.jsx must use the shared CRUD controller (./crud.js -> useResources)"
        )
    if re.search(r"\b(?:update|delete)[A-Z]\w*\s*\(", app_source):
        errors.append(
            "frontend/src/App.jsx calls the API client directly; mutations must go through useResources()"
        )


def _validate_frontend(errors, contract, frontend):
    api_source = _read(frontend / "src" / "api.js")
    if not api_source:
        errors.append("frontend/src/api.js is missing")
    elif "API_BASE" not in api_source:
        errors.append("frontend/src/api.js does not use API_BASE")
    app_source = _read(frontend / "src" / "App.jsx")
    if not app_source:
        errors.append("frontend/src/App.jsx is missing")
    elif "./api.js" not in app_source:
        errors.append("frontend/src/App.jsx must use the shared API client (./api.js)")
    elif api_source:
        _check_api_usage(errors, app_source, api_source)
    _check_crud_controller(errors, frontend, app_source)

    for resource in contract.resources:
        if api_source:
            if f"/{resource.api_path}/" not in api_source:
                errors.append(f"frontend/src/api.js does not call /api/{resource.api_path}/")
            for function in api_names(resource.name).values():
                if function not in api_source:
                    errors.append(f"frontend/src/api.js is missing {function}()")

        form, listing, item = resource.component_names
        components = frontend / "src" / "components"
        for component in (form, listing, item):
            if not (components / f"{component}.jsx").exists():
                errors.append(f"frontend component {component}.jsx is missing")
        page = frontend / "src" / "pages" / f"{resource.page_name}.jsx"
        if not page.exists():
            errors.append(f"frontend page {resource.page_name}.jsx is missing")
        else:
            page_source = _read(page)
            for component in (form, listing):
                if component not in page_source:
                    errors.append(f"{resource.page_name} does not use {component}")
        if app_source and resource.page_name not in app_source:
            errors.append(f"frontend/src/App.jsx does not render {resource.page_name}")

        # The shared field metadata is part of what renders the form: a field
        # declared there is rendered by the shared control component.
        schema_source = _read(frontend / "src" / "fieldSchema.js")
        haystack = (
            "\n".join(
                _read(components / f"{name}.jsx") + (_read(page) if page.exists() else "")
                for name in (form, listing, item)
            )
            + "\n"
            + schema_source
        )
        for field in resource.fields:
            if field.name not in haystack:
                errors.append(f"frontend does not reference contract field '{field.name}'")

        # The loop above is a substring test, so 'unit_price' would satisfy
        # 'price'. The shared metadata is the authoritative declaration: match a
        # whole `name: "..."` entry instead.
        declared_names = set(re.findall(r'name: "([A-Za-z_][A-Za-z0-9_]*)"', schema_source))
        for field in resource.fields:
            if field.name not in declared_names:
                errors.append(
                    f"frontend field metadata does not declare contract field '{field.name}'"
                )

        # Each component has its own duty: the form must offer every writable
        # field, and the row must not read a field the backend never declares.
        form_source = _read(components / f"{form}.jsx")
        shared_controls = "FieldControl" in form_source and f"FIELDS.{resource.name}" in form_source
        item_source = _read(components / f"{item}.jsx")
        if not shared_controls:
            errors.append(
                f"frontend form {form}.jsx does not use the shared FieldControl renderer "
                f"with FIELDS.{resource.name}"
            )
        if "FieldControl" not in item_source:
            errors.append(
                f"frontend component {item}.jsx does not use the shared FieldControl renderer"
            )
        for field in resource.fields:
            if field.name in form_source:
                continue
            if shared_controls and field.name in declared_names:
                continue
            errors.append(
                f"frontend form {form}.jsx does not offer contract field '{field.name}'"
            )
        for handler in re.findall(r"onChange=\{[^\n]*\}", form_source):
            # `onChange={(event) => setX(value)}` compiles but writes undefined,
            # so the input never updates state; the handler must read the event.
            if "event.target" not in handler and "target.value" not in handler:
                errors.append(
                    f"frontend form {form}.jsx ignores the change event: {handler.strip()}"
                )
        saving_at = form_source.find("setSaving(true)")
        validation_at = form_source.find("is required.")
        if -1 < saving_at < validation_at:
            errors.append(
                f"frontend form {form}.jsx marks itself saving before validating, "
                "which leaves the submit button disabled"
            )
        known = {field.name for field in resource.fields} | {"id", "created_at"}
        used = set(
            re.findall(r"\b(?:item|edit)\.([a-z_][a-z0-9_]*)", _read(components / f"{item}.jsx"))
        )
        undeclared = sorted(used - known)
        if undeclared:
            errors.append(
                f"frontend component {item}.jsx reads undeclared field(s): {', '.join(undeclared)}"
            )


# A generic Todo completion field is identified structurally: a model field, a
# serializer field, or a JavaScript field identifier. The plain word is common
# in legitimate status choices (`"completed"`), labels and prose, so it is not
# evidence by itself.
TODO_FIELD = "completed"
FIELD_IDENTIFIER_PATTERNS = (
    re.compile(r"\.completed\b"),
    re.compile(r"\bcompleted\s*[:=]"),
    re.compile(r"""name=["']completed["']"""),
)


def _reject_unrequested_fields(errors, contract, backend, frontend, check_frontend):
    declared_by_contract = any(
        field.name == TODO_FIELD for resource in contract.resources for field in resource.fields
    )
    if declared_by_contract:
        return
    for resource in contract.resources:
        app = backend / "apps" / resource.name
        if TODO_FIELD in _model_fields(_read(app / "models.py")):
            errors.append(
                f"{resource.name}: models.py declares the unrequested field '{TODO_FIELD}'"
            )
        if TODO_FIELD in _serializer_fields(_read(app / "serializers.py")):
            errors.append(
                f"{resource.name}: serializers.py exposes the unrequested field '{TODO_FIELD}'"
            )
    if not check_frontend:
        return
    for path in sorted((frontend / "src").rglob("*")):
        if not path.is_file() or path.suffix not in {".js", ".jsx"}:
            continue
        source = _read(path)
        if any(pattern.search(source) for pattern in FIELD_IDENTIFIER_PATTERNS):
            errors.append(f"{path.name} uses the unrequested field '{TODO_FIELD}'")
            return
