from django.db import models


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact_info = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name) or f"Supplier {self.pk}"

    class Meta:
        ordering = ["-created_at"]
