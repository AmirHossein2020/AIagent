from django.db import models


class TeamMember(models.Model):
    name = models.CharField(max_length=200)
    email = models.CharField(max_length=200, blank=True)
    role = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name) or f"TeamMember {self.pk}"

    class Meta:
        ordering = ["-created_at"]
