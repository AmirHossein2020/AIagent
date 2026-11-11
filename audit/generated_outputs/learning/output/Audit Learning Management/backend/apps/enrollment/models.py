from django.db import models


class Enrollment(models.Model):
    course = models.ForeignKey("course.Course", on_delete=models.CASCADE, related_name="enrollments")
    student = models.ForeignKey("student.Student", on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(max_length=200, choices=[("active", "active"), ("completed", "completed"), ("dropped", "dropped")], default='active')
    enrolled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.status) or f"Enrollment {self.pk}"

    class Meta:
        ordering = ["-created_at"]
