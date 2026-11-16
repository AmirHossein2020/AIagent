from django.db import models


class Enrolment(models.Model):
    student = models.ForeignKey("student.Student", on_delete=models.CASCADE, related_name="enrolments")
    course = models.ForeignKey("course.Course", on_delete=models.CASCADE, related_name="enrolments")
    status = models.CharField(max_length=200, choices=[("enrolled", "enrolled"), ("completed", "completed"), ("dropped", "dropped")])
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.status) or f"Enrolment {self.pk}"

    class Meta:
        ordering = ["-created_at"]
