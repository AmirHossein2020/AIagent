from django.db import models


class StockMovement(models.Model):
    product = models.ForeignKey("product.Product", on_delete=models.CASCADE, related_name="stock_movements")
    supplier = models.ForeignKey("supplier.Supplier", on_delete=models.CASCADE, related_name="stock_movements")
    quantity = models.IntegerField()
    movement_type = models.CharField(max_length=200, choices=[("in", "in"), ("out", "out")])
    timestamp = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.movement_type) or f"StockMovement {self.pk}"

    class Meta:
        ordering = ["-created_at"]
