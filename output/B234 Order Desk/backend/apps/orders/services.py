"""Transactional services for one resource; views contain no business logic."""

from django.db import transaction

from common import authorization
from common.errors import Conflict, NotFound
from common.workflows import STATUS_FIELD, TRANSITIONS

from .models import Order


def list_order(actor, *, page=1, page_size=25):
    """order.read (collection)."""
    queryset = authorization.visible_queryset(actor, "order", "read").order_by("id")
    count = queryset.count()
    start = (page - 1) * page_size
    return count, list(queryset[start : start + page_size])


def get_order(actor, pk):
    """order.read (object)."""
    authorization.require(actor, "order", "read")
    instance = authorization.visible_queryset(actor, "order", "read").filter(pk=pk).first()
    if instance is None:
        raise NotFound("No such object for this caller.")
    return instance


@transaction.atomic
def create_order(actor, data):
    """order.create."""
    authorization.require(actor, "order", "create")
    values = authorization.assign_identity(actor, "order", data)
    values.setdefault(STATUS_FIELD, "new")
    return Order.objects.create(**values)


@transaction.atomic
def update_order(actor, pk, data):
    """order.update."""
    instance = get_order(actor, pk)
    authorization.require(actor, "order", "update", instance)
    for key, value in data.items():
        setattr(instance, key, value)
    instance.save()
    return instance


@transaction.atomic
def transition_order(actor, pk, transition):
    """order.transition: only the declared edges, re-checked under a row lock."""
    spec = TRANSITIONS.get("order", {}).get(transition)
    if spec is None:
        raise NotFound("No such transition for this resource.")
    authorization.require(actor, "order", "transition")
    authorization.require_principal(actor, spec["actor"], "order")
    instance = (
        authorization.visible_queryset(actor, "order", "transition")
        .select_for_update()
        .filter(pk=pk)
        .first()
    )
    if instance is None:
        raise NotFound("No such object for this caller.")
    current = getattr(instance, STATUS_FIELD)
    if current != spec["source"]:
        raise Conflict(
            f"{transition} is not legal from {current!r}.",
            code="invalid_transition",
            details={"from": current, "expected": spec["source"]},
        )
    setattr(instance, STATUS_FIELD, spec["target"])
    instance.save(update_fields=[STATUS_FIELD])
    return instance

