"""Transactional services for one resource; views contain no business logic."""

from django.db import transaction

from common import authorization
from common.errors import Conflict, NotFound
from common.workflows import STATUS_FIELD, TRANSITIONS

from .models import Customer


def list_customer(actor, *, page=1, page_size=25):
    """customer.read (collection)."""
    queryset = authorization.visible_queryset(actor, "customer", "read").order_by("id")
    count = queryset.count()
    start = (page - 1) * page_size
    return count, list(queryset[start : start + page_size])


def get_customer(actor, pk):
    """customer.read (object)."""
    authorization.require(actor, "customer", "read")
    instance = authorization.visible_queryset(actor, "customer", "read").filter(pk=pk).first()
    if instance is None:
        raise NotFound("No such object for this caller.")
    return instance


@transaction.atomic
def create_customer(actor, data):
    """customer.create."""
    authorization.require(actor, "customer", "create")
    values = authorization.assign_identity(actor, "customer", data)
    return Customer.objects.create(**values)

