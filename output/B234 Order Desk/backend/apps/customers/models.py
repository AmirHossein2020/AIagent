"""Models generated from the contract: fields, relations and constraints."""

from django.db import models


class Customer(models.Model):
    name = models.CharField(max_length=200)
    owner = models.IntegerField(db_index=True)
    tenant = models.IntegerField(db_index=True)

    class Meta:
        ordering = ["id"]
        db_table = "customer"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uq_customer"),
        ]

    def __str__(self):
        return f"Customer {self.name}"

