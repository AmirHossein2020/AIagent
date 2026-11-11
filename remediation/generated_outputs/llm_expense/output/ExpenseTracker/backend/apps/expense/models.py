from django.db import models
from decimal import Decimal


class Expense(models.Model):
    description = models.TextField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    spent_date = models.DateField()
    recorded_at = models.DateTimeField()
    category = models.ForeignKey("category.Category", on_delete=models.CASCADE, related_name="expenses")
    payment_method = models.ForeignKey("payment_method.PaymentMethod", on_delete=models.CASCADE, related_name="expenses")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.description) or f"Expense {self.pk}"

    class Meta:
        ordering = ["-created_at"]
