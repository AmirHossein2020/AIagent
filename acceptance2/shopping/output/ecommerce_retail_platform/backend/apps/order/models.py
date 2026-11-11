from django.db import models
from decimal import Decimal


class Order(models.Model):
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order {self.pk}"

    class Meta:
        ordering = ["-created_at"]
