from django.db import models


class Course(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.title) or f"Course {self.pk}"

    class Meta:
        ordering = ["-created_at"]
