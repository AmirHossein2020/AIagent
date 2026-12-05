"""Bounded pagination: a client cannot ask for an unbounded page."""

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
