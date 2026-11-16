from django.db import models
from decimal import Decimal


class Expense(models.Model):
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    spent_on = models.DateField()
    category = models.ForeignKey("category.Category", on_delete=models.CASCADE, related_name="expenses")
    payment_method = models.ForeignKey("payment_method.PaymentMethod", on_delete=models.CASCADE, related_name="expenses")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.description) or f"Expense {self.pk}"

    class Meta:
        ordering = ["-created_at"]
