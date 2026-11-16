from django.db import models


class Task(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(max_length=200, choices=[("low", "low"), ("medium", "medium"), ("high", "high"), ("critical", "critical")])
    due_date = models.DateField(null=True, blank=True)
    project = models.ForeignKey("project.Project", on_delete=models.CASCADE, related_name="tasks")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.title) or f"Task {self.pk}"

    class Meta:
        ordering = ["-created_at"]
