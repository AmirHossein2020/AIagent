from django.db import models
from decimal import Decimal


class SpendEntry(models.Model):
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    occurred_at = models.DateTimeField()
    spend_type = models.ForeignKey("spend_type.SpendType", on_delete=models.CASCADE, related_name="spend_entries")
    payment_method = models.ForeignKey("payment_method.PaymentMethod", on_delete=models.CASCADE, related_name="spend_entries")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.spend_type) or f"SpendEntry {self.pk}"

    class Meta:
        ordering = ["-created_at"]
