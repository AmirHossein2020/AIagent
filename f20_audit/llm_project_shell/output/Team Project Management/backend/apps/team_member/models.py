from django.db import models


class TeamMember(models.Model):
    first_name = models.CharField(max_length=200)
    last_name = models.CharField(max_length=200)
    email = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.first_name) or f"TeamMember {self.pk}"

    class Meta:
        ordering = ["-created_at"]
