from django.db import models
from decimal import Decimal


class Product(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.ForeignKey("category.Category", on_delete=models.CASCADE, related_name="products")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name) or f"Product {self.pk}"

    class Meta:
        ordering = ["-created_at"]
