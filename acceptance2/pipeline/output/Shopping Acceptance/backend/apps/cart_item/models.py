from django.db import models


class CartItem(models.Model):
    product = models.ForeignKey("product.Product", on_delete=models.CASCADE, related_name="cart_items")
    quantity = models.IntegerField(null=True, blank=True, default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"CartItem {self.pk}"

    class Meta:
        ordering = ["-created_at"]
