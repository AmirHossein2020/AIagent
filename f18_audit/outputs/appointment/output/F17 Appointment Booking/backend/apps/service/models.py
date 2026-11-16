from django.db import models
from decimal import Decimal


class Service(models.Model):
    name = models.CharField(max_length=200)
    duration_minutes = models.IntegerField(null=True, blank=True, default=30)
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name) or f"Service {self.pk}"

    class Meta:
        ordering = ["-created_at"]
