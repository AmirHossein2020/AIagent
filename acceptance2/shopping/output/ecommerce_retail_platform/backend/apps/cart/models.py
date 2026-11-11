from django.db import models


class Cart(models.Model):
    is_active = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Cart {self.pk}"

    class Meta:
        ordering = ["-created_at"]
