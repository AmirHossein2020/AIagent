"""One error envelope for every failure: {error: {code, message, details}}."""

from django.http import Http404
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated as DrfNotAuthenticated,
    NotFound as DrfNotFound,
    PermissionDenied as DrfPermissionDenied,
    ValidationError,
)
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
