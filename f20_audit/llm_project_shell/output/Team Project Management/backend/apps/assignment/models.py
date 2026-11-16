from django.db import models


class Assignment(models.Model):
    task = models.ForeignKey("task.Task", on_delete=models.CASCADE, related_name="assignments")
    team_member = models.ForeignKey("team_member.TeamMember", on_delete=models.CASCADE, related_name="assignments")
    assigned_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.task) or f"Assignment {self.pk}"

    class Meta:
        ordering = ["-created_at"]
