from django.db import models


class OrderItem(models.Model):
    order = models.ForeignKey("order.Order", on_delete=models.CASCADE, related_name="order_items")
    product = models.ForeignKey("product.Product", on_delete=models.CASCADE, related_name="order_items")
    quantity = models.IntegerField(null=True, blank=True, default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"OrderItem {self.pk}"

    class Meta:
        ordering = ["-created_at"]
