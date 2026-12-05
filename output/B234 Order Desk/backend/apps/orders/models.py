"""Models generated from the contract: fields, relations and constraints."""

from django.db import models


class Order(models.Model):
    name = models.CharField(max_length=200)
    quantity = models.IntegerField()
    status = models.CharField(max_length=32, default="new")
    owner = models.IntegerField(db_index=True)
    tenant = models.IntegerField(db_index=True)
    note = models.TextField(null=True, blank=True)
    customer = models.ForeignKey("customers.Customer", on_delete=models.PROTECT, related_name="order_set")

    class Meta:
        ordering = ["id"]
        db_table = "order"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uq_order"),
        ]

    def __str__(self):
        return f"Order {self.name}"

