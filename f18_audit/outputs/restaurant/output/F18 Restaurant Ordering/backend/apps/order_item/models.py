from django.db import models
from decimal import Decimal


class OrderItem(models.Model):
    order = models.ForeignKey("order.Order", on_delete=models.CASCADE, related_name="order_items")
    menu_item = models.ForeignKey("menu_item.MenuItem", on_delete=models.CASCADE, related_name="order_items")
    quantity = models.IntegerField(null=True, blank=True, default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"OrderItem {self.pk}"

    class Meta:
        ordering = ["-created_at"]
