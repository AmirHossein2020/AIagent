from django.db import models


class Order(models.Model):
    customer = models.ForeignKey("customer.Customer", on_delete=models.CASCADE, related_name="orders")
    status = models.CharField(max_length=200, choices=[("pending", "pending"), ("preparing", "preparing"), ("ready", "ready"), ("completed", "completed"), ("cancelled", "cancelled")])
    order_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.customer) or f"Order {self.pk}"

    class Meta:
        ordering = ["-created_at"]
