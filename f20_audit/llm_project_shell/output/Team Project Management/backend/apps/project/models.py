from django.db import models


class Project(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=200, choices=[("planned", "planned"), ("in_progress", "in_progress"), ("completed", "completed"), ("on_hold", "on_hold")])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name) or f"Project {self.pk}"

    class Meta:
        ordering = ["-created_at"]
