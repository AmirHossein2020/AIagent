from django.db import models
from decimal import Decimal


class Product(models.Model):
    sku = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.sku) or f"Product {self.pk}"

    class Meta:
        ordering = ["-created_at"]
