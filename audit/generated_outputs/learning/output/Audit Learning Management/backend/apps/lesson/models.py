from django.db import models


class Lesson(models.Model):
    course = models.ForeignKey("course.Course", on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=200)
    position = models.IntegerField(null=True, blank=True, default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.title) or f"Lesson {self.pk}"

    class Meta:
        ordering = ["-created_at"]
