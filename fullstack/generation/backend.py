"""Django backend emission: settings, models, serializers, views, urls, admin, tests.

Every method and route is derived from :func:`fullstack.generation.api.build_endpoints`.
A class defines only the verbs its resource has approved operations for, so an
unapproved verb answers 405 because the method does not exist, not because a
runtime flag happened to be false.
"""

from fullstack.generation import api, service_layer

# Django model field per contract scalar type.
FIELD_IMPORTS = (
    "from django.db import models",
)


def _pascal(value):
    parts = [part for part in str(value).replace("-", "_").split("_") if part]
    return "".join(part[:1].upper() + part[1:] for part in parts) or "Item"


def _is_server_owned(resource, field_name):
    if field_name in (resource.owner_field, resource.tenant_field):
        return True
    if field_name == "status" and resource.states:
        return True
    return False


# --------------------------------------------------------------------- models
def _model_field(resource, field):
    """One Django field. A status column holds the contract's lifecycle states."""
    kwargs = []
    is_status = field.name == "status" and bool(resource.states)
    if field.type == "str":
        kwargs.append('max_length=32' if is_status else 'max_length=200')
    elif field.type == "text":
        pass
    elif field.type == "decimal":
        kwargs.extend(['max_digits=12', 'decimal_places=2'])
    if is_status and resource.initial:
        kwargs.append('default="%s"' % resource.initial)
    if not field.required and not is_status:
        kwargs.append('null=True')
        kwargs.append('blank=True')
    if field.name in (resource.owner_field, resource.tenant_field):
        kwargs.append('db_index=True')
    mapping = {
        "str": "models.CharField",
        "text": "models.TextField",
        "int": "models.IntegerField",
        "float": "models.FloatField",
        "decimal": "models.DecimalField",
        "bool": "models.BooleanField",
        "date": "models.DateField",
        "datetime": "models.DateTimeField",
    }
    return "    " + field.name + " = " + mapping[field.type] + "(" + ", ".join(kwargs) + ")"


def _relation_field(resource, relation, label):
    target = label
    kwargs = []
    kwargs.append(f'on_delete=models.{relation.on_delete}')
    kwargs.append(f'related_name="{resource.name}_set"')
    if relation.kind == "m2m":
        return (
            "    "
            + relation.name
            + ' = models.ManyToManyField("'
            + target
            + '", related_name="'
            + resource.name
            + '_set", blank=True)'
        )
    if relation.kind == "one_to_one":
        return (
            "    "
            + relation.name
            + ' = models.OneToOneField("'
            + target
            + '", on_delete=models.'
            + relation.on_delete
            + ', related_name="'
            + resource.name
            + '")'
        )
    if relation.on_delete == "SET_NULL":
        kwargs.append("null=True")
        kwargs.append("blank=True")
    return "    " + relation.name + ' = models.ForeignKey("' + target + '", ' + ", ".join(kwargs) + ")"


def models_module(resources, labels):
    lines = ['"""Models generated from the contract: fields, relations and constraints."""', "", "from django.db import models", ""]
    for resource in resources:
        lines.append("")
        lines.append(f"class {api.model_name(resource)}(models.Model):")
        if not resource.fields and not resource.relations:
            lines.append("    pass")
        for field in resource.fields:
            lines.append(_model_field(resource, field))
        for relation in resource.relations:
            lines.append(_relation_field(resource, relation, labels[relation.to]))
        lines.append("")
        lines.append("    class Meta:")
        lines.append('        ordering = ["id"]')
        lines.append(f'        db_table = "{resource.name}"')
        if resource.natural_key:
            constraint = "uq_" + resource.name
            fields = ", ".join(f'"{name}"' for name in resource.natural_key)
            lines.append("        constraints = [")
            lines.append(
                f'            models.UniqueConstraint(fields=[{fields}], name="{constraint}"),'
            )
            lines.append("        ]")
        lines.append("")
        lines.append("    def __str__(self):")
        label_field = next((field.name for field in resource.fields if field.type in ("str", "text")), "pk")
        lines.append(f'        return f"{api.model_name(resource)} {{self.{label_field}}}"')
        lines.append("")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- serializers
def _drf_field(field, *, write_only=False):
    mapping = {
        "str": "serializers.CharField",
        "text": "serializers.CharField",
        "int": "serializers.IntegerField",
        "float": "serializers.FloatField",
        "decimal": "serializers.DecimalField(max_digits=12, decimal_places=2)",
        "bool": "serializers.BooleanField",
        "date": "serializers.DateField",
        "datetime": "serializers.DateTimeField",
    }
    kwargs = []
    if not field.required:
        kwargs.append("required=False")
    if write_only:
        kwargs.append("write_only=True")
    return mapping[field.type] + "(" + ", ".join(kwargs) + ")"


def serializers_module(generation_input, resources):
    related = {}
    for resource in generation_input.resources:
        related[resource.name] = api.model_name(resource)
    lines = [
        '"""Explicit serializers: every writable field is a decision, not a default."""',
        "",
        "from rest_framework import serializers",
        "",
    ]
    for resource in resources:
        lines.append(f"from .models import {api.model_name(resource)}")
    for resource in resources:
        for relation in resource.relations:
            target = generation_input.resource(relation.to)
            if target.app != resource.app:
                lines.append(
                    f"from apps.{target.app}.models import {api.model_name(target)} as {api.model_name(target)}Model"
                )
    lines.append("")
    for resource in resources:
        model = api.model_name(resource)
        pii = set(resource.fields_for("pii"))
        sensitive = set(resource.fields_for("sensitive"))
        declared = []
        fields = ["id"]
        read_only = []
        for field in resource.fields:
            if field.name in sensitive:
                continue
            if field.name in pii:
                declared.append(f"    {field.name} = {_drf_field(field, write_only=True)}")
            fields.append(field.name)
        for relation in resource.relations:
            target_model = api.model_name(generation_input.resource(relation.to))
            if relation.to != resource.name and generation_input.resource(relation.to).app != resource.app:
                target_model += "Model"
            declared.append(
                f"    {relation.name}_id = serializers.PrimaryKeyRelatedField("
                f'source="{relation.name}", queryset={target_model}.objects.all())'
            )
            fields.append(relation.name + "_id")
        if resource.owner_field:
            read_only.append(resource.owner_field)
        if resource.tenant_field:
            read_only.append(resource.tenant_field)
        if resource.states:
            read_only.append("status")
        lines += [
            "",
            "",
            f"class {model}Serializer(serializers.ModelSerializer):",
        ]
        if declared:
            lines.extend(declared)
            lines.append("")
        lines.append("    class Meta:")
        lines.append(f"        model = {model}")
        lines.append("        fields = [" + ", ".join(f'"{name}"' for name in fields) + "]")
        if read_only:
            lines.append(
                "        read_only_fields = [" + ", ".join(f'"{name}"' for name in sorted(set(read_only))) + "]"
            )
        if resource.relations:
            lines += [
                "",
                "    def get_fields(self):",
                '        """A relation may only point at a row this caller can already see."""',
                "        fields = super().get_fields()",
                '        request = self.context.get("request")',
                '        actor = getattr(request, "user", None)',
                "        tenant = (",
                '            getattr(actor, "tenant_id", None)',
                '            if actor is not None and actor.is_authenticated',
                "            else None",
                "        )",
            ]
            for relation in resource.relations:
                target = generation_input.resource(relation.to)
                target_model = api.model_name(target)
                if target.app != resource.app:
                    target_model += "Model"
                field = relation.name + "_id"
                lines.append(f'        fields["{field}"].queryset = {target_model}.objects.none()')
                if target.tenant_field:
                    lines += [
                        "        if tenant is not None:",
                        f'            fields["{field}"].queryset = {target_model}.objects.filter(',
                        f"                {target.tenant_field}=tenant",
                        "            )",
                    ]
                else:
                    lines += [
                        "        if tenant is not None:",
                        f'            fields["{field}"].queryset = {target_model}.objects.all()',
                    ]
            lines.append("        return fields")
        lines.append("")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------- views
def _view_permission(resource, verb):
    return "AllowAny" if resource.access.mode(verb) == "public" else "IsAuthenticated"


def views_module(generation_input, resources):
    lines = [
        '"""Explicit API views: one class per resource, one method per approved verb."""',
        "",
        "from rest_framework import status",
        "from rest_framework.permissions import AllowAny, IsAuthenticated",
        "from rest_framework.response import Response",
        "from rest_framework.views import APIView",
        "",
        "from common.pagination import paginate_params",
        "",
        "from . import services",
        "from .serializers import " + ", ".join(api.model_name(resource) + "Serializer" for resource in resources),
        "",
    ]
    for resource in resources:
        model = api.model_name(resource)
        name = resource.name
        serializer = model + "Serializer"
        if f"{name}.read" in resource.operations:
            lines += [
                "",
                "",
                f"class {model}List(APIView):",
                f"    permission_classes = [{_view_permission(resource, 'read')}]",
                "",
                "    def get(self, request):",
                "        page, page_size = paginate_params(request)",
                f'        count, rows = services.list_{name}(request.user, page=page, page_size=page_size)',
                f'        return Response({{"count": count, "results": {serializer}(rows, many=True).data}})',
            ]
            if f"{name}.create" in resource.operations:
                lines += [
                    "",
                    "    def post(self, request):",
                    f'        serializer = {serializer}(data=request.data, context={{"request": request}})',
                    "        serializer.is_valid(raise_exception=True)",
                    f"        instance = services.create_{name}(request.user, serializer.validated_data)",
                    f"        return Response({serializer}(instance).data, status=status.HTTP_201_CREATED)",
                ]
            lines += [
                "",
                "",
                f"class {model}Detail(APIView):",
                f"    permission_classes = [{_view_permission(resource, 'read')}]",
                "",
                "    def get(self, request, pk):",
                f"        instance = services.get_{name}(request.user, pk)",
                f"        return Response({serializer}(instance).data)",
            ]
            if f"{name}.update" in resource.operations:
                lines += [
                    "",
                    "    def patch(self, request, pk):",
                    f"        instance = services.get_{name}(request.user, pk)",
                    f'        serializer = {serializer}(instance, data=request.data, partial=True, context={{"request": request}})',
                    "        serializer.is_valid(raise_exception=True)",
                    f"        instance = services.update_{name}(request.user, pk, serializer.validated_data)",
                    f"        return Response({serializer}(instance).data)",
                ]
            if f"{name}.delete" in resource.operations:
                lines += [
                    "",
                    "    def delete(self, request, pk):",
                    f"        services.delete_{name}(request.user, pk)",
                    "        return Response(status=status.HTTP_204_NO_CONTENT)",
                ]
    for resource in resources:
        if f"{resource.name}.transition" not in resource.operations:
            continue
        model = api.model_name(resource)
        serializer = model + "Serializer"
        for workflow in generation_input.workflows:
            if workflow.resource != resource.name:
                continue
            for transition in workflow.transitions:
                lines += [
                    "",
                    "",
                    f"class {model}{_pascal(transition.name)}Transition(APIView):",
                    f"    permission_classes = [{_view_permission(resource, 'transition')}]",
                    "",
                    "    def post(self, request, pk):",
                    f'        instance = services.transition_{resource.name}(request.user, pk, "{transition.name}")',
                    f"        return Response({serializer}(instance).data)",
                ]
    lines.append("")
    return "\n".join(lines) + "\n"


def urls_module(generation_input, resources):
    lines = ['"""Routes: one path per generated endpoint, and nothing else."""', "", "from django.urls import path", "", "from . import views", ""]
    entries = []
    owned = {resource.name for resource in resources}
    for endpoint in api.build_endpoints(generation_input):
        if endpoint.resource not in owned:
            continue
        if endpoint.verb == "read" and endpoint.collection:
            view = api.model_name(generation_input.resource(endpoint.resource)) + "List"
        elif endpoint.verb == "transition":
            view = (
                api.model_name(generation_input.resource(endpoint.resource))
                + _pascal(endpoint.transition)
                + "Transition"
            )
        else:
            view = api.model_name(generation_input.resource(endpoint.resource)) + "Detail"
        route = endpoint.path[len("/api/") :].replace("{pk}", "<int:pk>")
        entries.append((route, view))
    lines.append("urlpatterns = [")
    seen = set()
    for route, view in entries:
        key = (route, view)
        if key in seen:
            continue
        seen.add(key)
        lines.append(f'    path("{route}", views.{view}.as_view()),')
    lines.append("]")
    lines.append("")
    del resources
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------- admin
def admin_module(generation_input, resources):
    lines = [
        '"""Admin: registered resources only, and never a tenant-isolation bypass."""',
        "",
        "from django.contrib import admin",
        "",
    ]
    for resource in resources:
        lines.append(f"from .models import {api.model_name(resource)}")
    lines.append("")
    for resource in resources:
        model = api.model_name(resource)
        sensitive = list(resource.fields_for("sensitive"))
        listing = [field.name for field in resource.fields if field.name not in sensitive][:6]
        lines += [
            "",
            "",
            f"@admin.register({model})",
            f"class {model}Admin(admin.ModelAdmin):",
            "    list_display = (" + ", ".join(f'"{name}"' for name in listing) + ",)" if listing else "    list_display = (\"pk\",)",
        ]
        if sensitive:
            lines.append("    exclude = (" + ", ".join(f'"{name}"' for name in sensitive) + ",)")
        readonly = sorted(
            set(
                ([resource.owner_field] if resource.owner_field else [])
                + ([resource.tenant_field] if resource.tenant_field else [])
                + (["status"] if resource.states else [])
            )
        )
        if readonly:
            lines.append("    readonly_fields = (" + ", ".join(f'"{name}"' for name in readonly) + ",)")
        if resource.tenant_field:
            lines += [
                "",
                "    def get_queryset(self, request):",
                "        queryset = super().get_queryset(request)",
                "        if request.user.is_superuser:",
                "            return queryset",
                "        if request.user.tenant_id is None:",
                "            return queryset.none()",
                f'        return queryset.filter({resource.tenant_field}=request.user.tenant_id)',
            ]
    lines.append("")
    del generation_input
    return "\n".join(lines) + "\n"


def apps_module(resource):
    return "\n".join(
        [
            "from django.apps import AppConfig",
            "",
            "",
            f"class {_pascal(resource.app)}Config(AppConfig):",
            '    default_auto_field = "django.db.models.BigAutoField"',
            f'    name = "apps.{resource.app}"',
            "",
        ]
    )


def accounts_app_module():
    return "\n".join(
        [
            "from django.apps import AppConfig",
            "",
            "",
            "class AccountsConfig(AppConfig):",
            '    default_auto_field = "django.db.models.BigAutoField"',
            '    name = "apps.accounts"',
            "",
        ]
    )


def _needs_tenant(generation_input):
    return any(resource.tenant_field for resource in generation_input.resources)


def accounts_admin_module(generation_input):
    """The user admin, listing only columns the user model actually declares.

    ``tenant_id`` exists only when a resource is tenant-scoped. Listing it always
    made Django's system check fail (admin.E108) for every single-owner project,
    so generation could never publish one (B2.4 scenario F).
    """
    listing = (
        '("username", "is_staff", "tenant_id")'
        if _needs_tenant(generation_input)
        else '("username", "is_staff")'
    )
    return (
        "from django.contrib import admin\n\nfrom .models import User\n\n\n"
        "@admin.register(User)\nclass UserAdmin(admin.ModelAdmin):\n"
        "    list_display = " + listing + "\n"
        '    exclude = ("password",)\n'
    )


def accounts_models_module(generation_input):
    needs_tenant = _needs_tenant(generation_input)
    lines = [
        '"""The generated user: session identity plus the server-side tenant boundary."""',
        "",
        "from django.contrib.auth.models import AbstractUser",
        "from django.db import models",
        "",
        "",
        "class User(AbstractUser):",
        '    """Tenant identity is read from here, never from the request body."""',
        "",
        "    email = models.EmailField(blank=True)",
    ]
    if needs_tenant:
        lines += [
            "    tenant_id = models.IntegerField(null=True, blank=True, db_index=True)",
        ]
    lines.append("")
    return "\n".join(lines) + "\n"


def settings_module(generation_input):
    apps = [resource.app for resource in generation_input.resources]
    ordered = []
    for app in sorted(set(apps)):
        ordered.append(f'"apps.{app}"')
    middleware = [
        '"django.middleware.security.SecurityMiddleware"',
        '"django.contrib.sessions.middleware.SessionMiddleware"',
        '"django.middleware.common.CommonMiddleware"',
        '"django.middleware.csrf.CsrfViewMiddleware"',
        '"django.contrib.auth.middleware.AuthenticationMiddleware"',
        '"django.contrib.messages.middleware.MessageMiddleware"',
        '"django.middleware.clickjacking.XFrameOptionsMiddleware"',
    ]
    template = '''"""Settings for the generated project. Every secret comes from the environment."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "insecure-development-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = [item.strip() for item in os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if item.strip()]
# The generated frontend's development server runs on its own port and proxies
# /api to this backend, so the browser's Origin is the Vite origin. Without it the
# session login is refused with 403 even though the API itself is same-origin from
# the proxy's point of view. Development only: a deployed app is served from one
# origin, and an explicit value always wins.
_DEV_CSRF_ORIGINS = "http://127.0.0.1:5173,http://localhost:5173"
_csrf_env = os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS")
CSRF_TRUSTED_ORIGINS = [
    item.strip()
    for item in (_csrf_env if _csrf_env is not None else (_DEV_CSRF_ORIGINS if DEBUG else "")).split(",")
    if item.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "apps.accounts",
@@APPS@@
]

MIDDLEWARE = [
@@MIDDLEWARE@@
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
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("DJANGO_DB_PATH", str(BASE_DIR / "db.sqlite3")),
    }
}

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Session authentication (D5a): the session cookie is the credential, CSRF is
# enforced on every unsafe method, and the cookie is never readable by scripts.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", False)
CSRF_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", False)
SESSION_ENGINE = "django.contrib.sessions.backends.db"
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "EXCEPTION_HANDLER": "common.errors.exception_handler",
    "UNAUTHENTICATED_USER": "django.contrib.auth.models.AnonymousUser",
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO")},
}
'''
    middleware_block = "\n".join("    " + item + "," for item in middleware)
    apps_block = "\n".join("    " + item + "," for item in ordered)
    return template.replace("@@MIDDLEWARE@@", middleware_block).replace("@@APPS@@", apps_block)


def requirements_module():
    return "Django>=5.1,<5.2\ndjangorestframework>=3.15,<3.16\n"


def manage_module():
    return '''#!/usr/bin/env python
"""Django's command-line utility for the generated project."""

import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("Django is not installed; see requirements.txt") from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
'''


def _config_module(name):
    if name == "wsgi":
        return 'import os\n\nfrom django.core.wsgi import get_wsgi_application\n\nos.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")\napplication = get_wsgi_application()\n'
    if name == "asgi":
        return 'import os\n\nfrom django.core.asgi import get_asgi_application\n\nos.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")\napplication = get_asgi_application()\n'
    return ""


def config_urls_module(generation_input):
    apps = sorted({resource.app for resource in generation_input.resources})
    lines = [
        '"""URL configuration: admin, session auth and the generated API only."""',
        "",
        "from django.contrib import admin",
        "from django.urls import include, path",
        "",
        "from common import auth_views",
        "",
        "urlpatterns = [",
        '    path("admin/", admin.site.urls),',
        '    path("api/auth/csrf/", auth_views.CsrfView.as_view()),',
        '    path("api/auth/login/", auth_views.LoginView.as_view()),',
        '    path("api/auth/logout/", auth_views.LogoutView.as_view()),',
        '    path("api/auth/session/", auth_views.SessionView.as_view()),',
    ]
    for app in apps:
        lines.append(f'    path("api/", include("apps.{app}.urls")),')
    lines.append("]")
    lines.append("")
    return "\n".join(lines)


ERRORS_MODULE = '''"""One error envelope for every failure: {error: {code, message, details}}."""

from django.db import IntegrityError
from django.http import Http404
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated as DrfNotAuthenticated,
    NotFound as DrfNotFound,
    PermissionDenied as DrfPermissionDenied,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


class NotAuthenticated(APIException):
    status_code = 403
    default_detail = "Authentication is required."
    default_code = "not_authenticated"


class PolicyDenied(APIException):
    status_code = 403
    default_detail = "This operation is not permitted."
    default_code = "permission_denied"


class NotFound(APIException):
    status_code = 404
    default_detail = "No such object for this caller."
    default_code = "not_found"


class Conflict(APIException):
    status_code = 409
    default_detail = "The request conflicts with the current state."
    default_code = "conflict"

    def __init__(self, detail=None, code=None, details=None):
        super().__init__(detail, code)
        self.error_code = code or "conflict"
        self.error_details = dict(details or {})


def _code_for(exc):
    if isinstance(exc, ValidationError):
        return "validation_error"
    if isinstance(exc, (NotAuthenticated, DrfNotAuthenticated, AuthenticationFailed)):
        return "not_authenticated"
    if isinstance(exc, (PolicyDenied, DrfPermissionDenied)):
        return "permission_denied"
    if isinstance(exc, (NotFound, DrfNotFound, Http404)):
        return "not_found"
    if isinstance(exc, Conflict):
        return getattr(exc, "error_code", None) or "conflict"
    return "http_error"


def _message_for(exc):
    detail = getattr(exc, "detail", None)
    if isinstance(detail, dict):
        return "The request could not be processed."
    if isinstance(detail, list) and detail:
        return str(detail[0])
    if detail:
        return str(detail)
    return str(exc) or "The request could not be processed."


def exception_handler(exc, context):
    if isinstance(exc, IntegrityError):
        # A declared constraint (a unique booking slot, a duplicate order line) is
        # a business answer, not a server fault. It used to escape DRF's handler
        # as an unhandled 500 instead of a conflict the client can explain.
        return Response(
            {
                "error": {
                    "code": "conflict",
                    "message": "The request conflicts with the current state.",
                    "details": {},
                }
            },
            status=409,
        )
    response = drf_exception_handler(exc, context)
    if response is None:
        return None
    details = getattr(exc, "error_details", None)
    if details is None:
        details = response.data if isinstance(response.data, dict) else {"detail": response.data}
    response.data = {
        "error": {
            "code": _code_for(exc),
            "message": _message_for(exc),
            "details": details,
        }
    }
    return response
'''

PAGINATION_MODULE = '''"""Bounded pagination: a client cannot ask for an unbounded page."""

from rest_framework.exceptions import ValidationError

MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 25


def paginate_params(request):
    try:
        page = int(request.query_params.get("page", 1))
        page_size = int(request.query_params.get("page_size", DEFAULT_PAGE_SIZE))
    except (TypeError, ValueError) as error:
        raise ValidationError({"detail": "page and page_size must be integers."}) from error
    if page < 1:
        raise ValidationError({"page": "page must be at least 1."})
    if page_size < 1 or page_size > MAX_PAGE_SIZE:
        raise ValidationError({"page_size": f"page_size must be between 1 and {MAX_PAGE_SIZE}."})
    return page, page_size
'''

AUTH_VIEWS_MODULE = '''"""Session authentication endpoints (D5a). No registration, no password reset."""

from django.contrib.auth import authenticate, logout as django_logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.errors import NotAuthenticated


def _session(user):
    return {
        "authenticated": bool(user and user.is_authenticated),
        "user": (
            {
                "id": user.id,
                "username": user.username,
                "is_staff": bool(user.is_staff),
                "tenant_id": getattr(user, "tenant_id", None),
            }
            if user and user.is_authenticated
            else None
        ),
        "csrf_token": "",
    }


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        from django.middleware.csrf import get_token

        return Response({"csrf_token": get_token(request)})


@method_decorator(ensure_csrf_cookie, name="dispatch")
class SessionView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from django.middleware.csrf import get_token

        payload = _session(getattr(request, "user", None))
        payload["csrf_token"] = get_token(request)
        return Response(payload)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        from django.contrib.auth import login
        from django.middleware.csrf import get_token

        username = str(request.data.get("username") or "")
        password = str(request.data.get("password") or "")
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            raise NotAuthenticated("Invalid credentials.")
        login(request, user)
        payload = _session(user)
        payload["csrf_token"] = get_token(request)
        return Response(payload)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        django_logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)
'''


def _test_payload(resource, generation_input):
    parts = []
    for index, field in enumerate(api.input_fields(resource)):
        if field.type in ("int", "decimal"):
            value = str(index + 1)
        elif field.type == "float":
            value = str(index + 1) + ".5"
        elif field.type == "bool":
            value = "True"
        elif field.type == "date":
            value = "'2026-01-0" + str(min(index + 1, 9)) + "'"
        elif field.type == "datetime":
            value = "'2026-01-01T00:00:00Z'"
        else:
            value = 'self.next_value("' + _pascal(field.name) + '")'
        parts.append(f'"{field.name}": {value}')
    return "{" + ", ".join(parts) + "}"


def tests_module(generation_input, resource):
    model = api.model_name(resource)
    name = resource.name
    workflow = next((item for item in generation_input.workflows if item.resource == resource.name), None)
    lines = [
        '"""Generated API tests: persistence, session auth, tenant isolation and workflow."""',
        "",
        "from django.test import Client, TestCase",
        "",
        "from apps.accounts.models import User",
        "",
        f"from .models import {model}",
    ]
    for relation in resource.relations:
        target = generation_input.resource(relation.to)
        if target.name != resource.name:
            lines.append(f"from apps.{target.app}.models import {api.model_name(target)}")
    lines += [
        "",
        "",
        f"class {model}ApiTests(TestCase):",
        "    tenant = 101",
        "    other_tenant = 202",
        "",
        "    def setUp(self):",
    ]
    # A single-owner project has no tenant column on User, so seeding one would
    # make every generated test error before it ran (B2.4 scenario F).
    if _needs_tenant(generation_input):
        lines += [
            '        self.user = User.objects.create_user(username="owner", password="pw-b234-strong", tenant_id=self.tenant)',
            '        self.other = User.objects.create_user(username="other", password="pw-b234-strong", tenant_id=self.other_tenant)',
            '        self.staff = User.objects.create_user(username="staff", password="pw-b234-strong", tenant_id=self.tenant, is_staff=True)',
        ]
    else:
        lines += [
            '        self.user = User.objects.create_user(username="owner", password="pw-b234-strong")',
            '        self.other = User.objects.create_user(username="other", password="pw-b234-strong")',
            '        self.staff = User.objects.create_user(username="staff", password="pw-b234-strong", is_staff=True)',
        ]
    # The client must act as a principal the access model actually admits: a
    # staff-only surface tested as a non-staff owner answered 403 everywhere.
    # Only the read surface decides this: an owner-scoped update on an otherwise
    # authenticated resource must still run as its owner.
    staff_surface = resource.access.mode("read") == "staff"
    principal = "self.staff" if staff_surface else "self.user"
    lines += [
        "        self.client = Client()",
        f"        self.client.force_login({principal})",
        "        self._sequence = 0",
        "",
        "    def next_value(self, label):",
        "        self._sequence += 1",
        '        return f"{label} {self._sequence}"',
        "",
        "    def payload(self, **overrides):",
        f"        data = {_test_payload(resource, generation_input)}",
        "        data.update(overrides)",
        "        return data",
        "",
        "    def related(self):",
        "        values = {}",
    ]
    for relation in resource.relations:
        target = generation_input.resource(relation.to)
        target_model = api.model_name(target)
        required = api.input_fields(target)
        args = []
        for index, field in enumerate(required):
            if field.type in ("int", "decimal"):
                value = index + 1
            elif field.type == "float":
                value = index + 1.5
            elif field.type == "bool":
                value = True
            elif field.type == "date":
                value = "2026-01-01"
            elif field.type == "datetime":
                value = "2026-01-01T00:00:00Z"
                args.append(f"{field.name}={value!r}")
                continue
            else:
                args.append(f'{field.name}=self.next_value("{_pascal(field.name)}")')
                continue
            args.append(f"{field.name}={value!r}")
        if target.owner_field:
            args.append(f"{target.owner_field}=self.user.id")
        if target.tenant_field:
            args.append(f"{target.tenant_field}=self.tenant")
        lines += [
            f"        {relation.name} = {target_model}.objects.create({', '.join(args)})",
            f'        values["{relation.name}_id"] = {relation.name}.id',
        ]
    lines += [
        "        return values",
        "",
        "    def create_instance(self, user=None, tenant=None):",
        f"        values = dict(self.payload(), **self.related())",
    ]
    if resource.owner_field:
        lines.append(f'        values["{resource.owner_field}"] = (user or self.user).id')
    if resource.tenant_field:
        lines.append(f'        values["{resource.tenant_field}"] = tenant if tenant is not None else self.tenant')
    lines += [
        f"        return {model}.objects.create(**values)",
        "",
    ]
    if f"{name}.read" in resource.operations and resource.access.mode("read") != "public":
        lines += [
            "    def test_list_requires_authentication(self):",
            f'        response = Client().get("/api/{name}/")',
            "        self.assertIn(response.status_code, (401, 403))",
            "",
            f"    def test_list_is_scoped_to_the_callers_tenant(self):",
            "        mine = self.create_instance()",
            "        theirs = self.create_instance(user=self.other, tenant=self.other_tenant)",
            f'        response = self.client.get("/api/{name}/")',
            "        self.assertEqual(response.status_code, 200)",
            "        ids = [row[\"id\"] for row in response.json()[\"results\"]]",
            "        self.assertIn(mine.id, ids)",
            "        self.assertNotIn(theirs.id, ids)",
            "",
            f"    def test_a_foreign_object_is_not_visible(self):",
            "        theirs = self.create_instance(user=self.other, tenant=self.other_tenant)",
            f'        response = self.client.get(f"/api/{name}/{{theirs.id}}/")',
            "        self.assertEqual(response.status_code, 404)",
            "",
        ]
    if f"{name}.create" in resource.operations:
        lines += [
            "    def test_create_persists_and_assigns_identity_server_side(self):",
            "        data = dict(self.payload(), **self.related())",
        ]
        if resource.owner_field:
            lines.append(f'        data["{resource.owner_field}"] = 9999')
        if resource.tenant_field:
            lines.append(f'        data["{resource.tenant_field}"] = 9999')
        lines += [
            f'        response = self.client.post("/api/{name}/", data, content_type="application/json")',
            "        self.assertEqual(response.status_code, 201, response.content)",
            f"        self.assertEqual({model}.objects.count(), 1)",
            f"        stored = {model}.objects.get()",
        ]
        if resource.owner_field:
            lines.append(f"        self.assertEqual(stored.{resource.owner_field}, self.user.id)")
        if resource.tenant_field:
            lines.append(f"        self.assertEqual(stored.{resource.tenant_field}, self.tenant)")
        if resource.states and resource.initial:
            lines.append(f'        self.assertEqual(stored.status, "{resource.initial}")')
        lines.append("")
        tenant_relations = [
            relation
            for relation in resource.relations
            if generation_input.resource(relation.to).tenant_field
        ]
        if tenant_relations:
            lines += [
                "    def test_a_relation_must_belong_to_the_callers_tenant(self):",
                "        related = self.related()",
                "        client = Client()",
                "        client.force_login(self.other)",
                "        data = dict(self.payload(), **related)",
                f'        response = client.post("/api/{name}/", data, content_type="application/json")',
                "        self.assertEqual(response.status_code, 400)",
                "",
            ]
        lines += [
            "    def test_create_requires_csrf_when_csrf_is_enforced(self):",
            f'        client = Client(enforce_csrf_checks=True)',
            "        client.force_login(self.user)",
            '        response = client.post("/api/%s/", {}, content_type="application/json")' % name,
            "        self.assertEqual(response.status_code, 403)",
            "",
        ]
    if f"{name}.update" in resource.operations:
        lines += [
            "    def test_update_is_permitted_by_the_access_model(self):",
            "        instance = self.create_instance()",
        ]
        text_field = next((field for field in api.input_fields(resource) if field.type in ("str", "text")), None)
        if text_field:
            lines += [
                f'        response = self.client.patch(f"/api/{name}/{{instance.id}}/", {{"{text_field.name}": "Updated"}}, content_type="application/json")',
                "        self.assertEqual(response.status_code, 200, response.content)",
                f'        instance.refresh_from_db()',
                f'        self.assertEqual(instance.{text_field.name}, "Updated")',
            ]
        else:
            lines += [
                f'        response = self.client.patch(f"/api/{name}/{{instance.id}}/", {{}}, content_type="application/json")',
                "        self.assertEqual(response.status_code, 200, response.content)",
            ]
        lines.append("")
        if resource.access.mode("update") == "owner":
            lines += [
                "    def test_a_non_owner_cannot_update(self):",
                "        instance = self.create_instance()",
                "        client = Client()",
                "        client.force_login(self.other)",
                f'        response = client.patch(f"/api/{name}/{{instance.id}}/", {{}}, content_type="application/json")',
                "        self.assertEqual(response.status_code, 404)",
                "",
            ]
    if f"{name}.transition" in resource.operations and workflow is not None:
        transition = workflow.transitions[0]
        actor_name = "self.staff" if workflow.actor_principal == "staff" else "self.user"
        lines += [
            "    def test_a_declared_transition_moves_the_declared_edge(self):",
            "        instance = self.create_instance()",
            f"        client = Client()",
            f"        client.force_login({actor_name})",
            f'        response = client.post(f"/api/{name}/{{instance.id}}/transitions/{transition.name}/")',
            "        self.assertEqual(response.status_code, 200, response.content)",
            "        instance.refresh_from_db()",
            f'        self.assertEqual(instance.status, "{transition.target}")',
            "",
            "    def test_an_illegal_transition_is_refused(self):",
            "        instance = self.create_instance()",
            f'        {model}.objects.filter(pk=instance.pk).update(status="{transition.target}")',
            f"        client = Client()",
            f"        client.force_login({actor_name})",
            f'        response = client.post(f"/api/{name}/{{instance.id}}/transitions/{transition.name}/")',
            "        self.assertEqual(response.status_code, 409)",
            '        self.assertEqual(response.json()["error"]["code"], "invalid_transition")',
            "",
        ]
        if workflow.actor_principal in ("staff", "owner"):
            lines += [
                "    def test_an_unauthorized_actor_cannot_transition(self):",
                "        instance = self.create_instance()",
                "        client = Client()",
                "        client.force_login(self.user)",
                f'        response = client.post(f"/api/{name}/{{instance.id}}/transitions/{transition.name}/")',
                "        self.assertIn(response.status_code, (403, 404))",
                "",
            ]
    if f"{name}.delete" in resource.operations:
        lines += [
            "    def test_delete_removes_the_row(self):",
            "        instance = self.create_instance()",
            f'        response = self.client.delete(f"/api/{name}/{{instance.id}}/")',
            "        self.assertEqual(response.status_code, 204)",
            f"        self.assertFalse({model}.objects.filter(pk=instance.pk).exists())",
            "",
        ]
    return "\n".join(lines) + "\n"


def backend_files(generation_input):
    """``{relative path: text}`` for the whole Django project."""
    files = {
        "backend/manage.py": manage_module(),
        "backend/requirements.txt": requirements_module(),
        "backend/config/__init__.py": "",
        "backend/config/settings.py": settings_module(generation_input),
        "backend/config/urls.py": config_urls_module(generation_input),
        "backend/config/wsgi.py": _config_module("wsgi"),
        "backend/config/asgi.py": _config_module("asgi"),
        "backend/common/__init__.py": "",
        "backend/common/errors.py": ERRORS_MODULE,
        "backend/common/pagination.py": PAGINATION_MODULE,
        "backend/common/auth_views.py": AUTH_VIEWS_MODULE,
        "backend/common/authorization.py": service_layer.authorization_module(generation_input),
        "backend/common/workflows.py": service_layer.workflows_module(generation_input),
        "backend/apps/__init__.py": "",
        "backend/apps/accounts/__init__.py": "",
        "backend/apps/accounts/apps.py": accounts_app_module(),
        "backend/apps/accounts/models.py": accounts_models_module(generation_input),
        "backend/apps/accounts/admin.py": accounts_admin_module(generation_input),
        "backend/apps/accounts/migrations/__init__.py": "",
    }
    labels = {
        resource.name: resource.app + "." + api.model_name(resource)
        for resource in generation_input.resources
    }
    by_app = {}
    for resource in generation_input.resources:
        by_app.setdefault(resource.app, []).append(resource)
    for app, resources in sorted(by_app.items()):
        files[f"backend/apps/{app}/__init__.py"] = ""
        files[f"backend/apps/{app}/apps.py"] = apps_module(resources[0])
        files[f"backend/apps/{app}/migrations/__init__.py"] = ""
        files[f"backend/apps/{app}/models.py"] = models_module(resources, labels)
        files[f"backend/apps/{app}/serializers.py"] = serializers_module(generation_input, resources)
        files[f"backend/apps/{app}/services.py"] = "\n\n".join(
            service_layer.services_module(generation_input, resource) for resource in resources
        )
        files[f"backend/apps/{app}/views.py"] = views_module(generation_input, resources)
        files[f"backend/apps/{app}/urls.py"] = urls_module(generation_input, resources)
        files[f"backend/apps/{app}/admin.py"] = admin_module(generation_input, resources)
        files[f"backend/apps/{app}/tests.py"] = "\n\n".join(
            tests_module(generation_input, resource) for resource in resources
        )
    return files


__all__ = ["backend_files"]
