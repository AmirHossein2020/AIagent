from django.db import models


class Order(models.Model):
    customer = models.ForeignKey("customer.Customer", on_delete=models.CASCADE, related_name="orders")
    status = models.CharField(max_length=200, choices=[("open", "open"), ("preparing", "preparing"), ("served", "served"), ("paid", "paid")], default='open')
    placed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.status) or f"Order {self.pk}"

    class Meta:
        ordering = ["-created_at"]
