from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name) or f"Category {self.pk}"

    class Meta:
        ordering = ["-created_at"]
