from django.db import models


class Member(models.Model):
    name = models.CharField(max_length=200)
    membership_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name) or f"Member {self.pk}"

    class Meta:
        ordering = ["-created_at"]
