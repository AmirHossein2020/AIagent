from django.db import models


class Task(models.Model):
    project = models.ForeignKey("project.Project", on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=200)
    priority = models.CharField(max_length=200, choices=[("low", "low"), ("medium", "medium"), ("high", "high")], default='medium')
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=200, choices=[("todo", "todo"), ("in_progress", "in_progress"), ("done", "done")], default='todo')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.title) or f"Task {self.pk}"

    class Meta:
        ordering = ["-created_at"]
