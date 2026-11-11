from django.db import models


class Order(models.Model):
    customer_name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.customer_name) or f"Order {self.pk}"

    class Meta:
        ordering = ["-created_at"]
