from django.db import models


class Note(models.Model):
    title = models.CharField(max_length=200)
    body = models.TextField()
    pinned = models.BooleanField()
    tags = models.ManyToManyField("tag.Tag", related_name="notes", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.title) or f"Note {self.pk}"

    class Meta:
        ordering = ["-created_at"]
