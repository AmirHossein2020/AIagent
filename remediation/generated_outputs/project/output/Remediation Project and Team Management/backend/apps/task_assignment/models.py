from django.db import models


class TaskAssignment(models.Model):
    task = models.ForeignKey("task.Task", on_delete=models.CASCADE, related_name="task_assignments")
    team_member = models.ForeignKey("team_member.TeamMember", on_delete=models.CASCADE, related_name="task_assignments")
    assigned_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"TaskAssignment {self.pk}"

    class Meta:
        ordering = ["-created_at"]
