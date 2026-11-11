"""Deterministic parsing for generated Python dependency files."""

import re


# These are display/import names that language models commonly confuse with
# installable distribution names.  Keep this table intentionally small: it is
# a correction table, not a package-name guessing service.
PACKAGE_ALIASES = {
    "django": "Django",
    "django rest framework": "djangorestframework",
    "drf": "djangorestframework",
    "django-rest-framework": "djangorestframework",
    "django_rest_framework": "djangorestframework",
    "djangorestframework": "djangorestframework",
    "rest framework": "djangorestframework",
    "rest_framework": "djangorestframework",
    "django cors headers": "django-cors-headers",
    "django-cors-headers": "django-cors-headers",
    "django_cors_headers": "django-cors-headers",
}


def _normalise_name(name: str) -> str | None:
    key = name.strip().lower()
    if key in PACKAGE_ALIASES:
        return PACKAGE_ALIASES[key]
    # A valid distribution name must not contain whitespace.  This prevents a
    # human-readable label such as "Django REST Framework" from slipping in.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name.strip()):
        return None
    return re.sub(r"[-_.]+", "-", name.strip()).lower()


def normalize_requirements(content: str) -> str:
    """Return safe requirement lines or raise ValueError without guessing.

    Semicolon-separated human labels are a known model failure mode. They are
    split only when every part is a known alias; environment markers and other
    ambiguous semicolon expressions are rejected.
    """
    normalized: list[str] = []
    errors: list[str] = []

    for raw_line in str(content).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split(";")]
        if len(parts) > 1:
            aliases = [_normalise_name(part) for part in parts]
            if all(aliases) and all(part.lower() in PACKAGE_ALIASES for part in parts):
                normalized.extend(aliases)
                continue
            errors.append(line)
            continue

        match = re.fullmatch(r"(.+?)(\s*(?:(?:===|==|!=|<=|>=|~=|<|>)\s*[A-Za-z0-9.*+!_,<>=~.-]+))?", line)
        if not match:
            errors.append(line)
            continue
        name, specifier = match.groups()
        package = _normalise_name(name)
        if not package:
            errors.append(line)
            continue
        candidate = package + (specifier or "")
        # URLs, extras, environment markers, and editable options are not
        # accepted in generated requirements.  The compact grammar above is
        # deliberate: it leaves no room for a prose package label.
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*(?:\s*(?:(?:===|==|!=|<=|>=|~=|<|>)\s*[A-Za-z0-9.*+!_,<>=~.-]+))?", candidate):
            errors.append(line)
            continue
        normalized.append(candidate.replace(" ", ""))

    if errors:
        raise ValueError("Invalid requirement line(s): " + ", ".join(errors))
    if not normalized:
        raise ValueError("requirements.txt contains no installable packages")
    return "\n".join(dict.fromkeys(normalized)) + "\n"
