from django.db import models


class PaymentMethod(models.Model):
    name = models.CharField(max_length=200)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name) or f"PaymentMethod {self.pk}"

    class Meta:
        ordering = ["-created_at"]
