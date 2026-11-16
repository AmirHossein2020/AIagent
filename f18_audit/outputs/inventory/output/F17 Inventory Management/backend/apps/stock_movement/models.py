from django.db import models


class StockMovement(models.Model):
    product = models.ForeignKey("product.Product", on_delete=models.CASCADE, related_name="stock_movements")
    supplier = models.ForeignKey("supplier.Supplier", on_delete=models.CASCADE, related_name="stock_movements", null=True, blank=True)
    quantity = models.IntegerField()
    timestamp = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"StockMovement {self.pk}"

    class Meta:
        ordering = ["-created_at"]
