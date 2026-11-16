from django.db import models


class Appointment(models.Model):
    customer = models.ForeignKey("customer.Customer", on_delete=models.CASCADE, related_name="appointments")
    service = models.ForeignKey("service.Service", on_delete=models.CASCADE, related_name="appointments")
    staff_member = models.ForeignKey("staff_member.StaffMember", on_delete=models.CASCADE, related_name="appointments")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=200, choices=[("scheduled", "scheduled"), ("completed", "completed"), ("cancelled", "cancelled")], default='scheduled')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.status) or f"Appointment {self.pk}"

    class Meta:
        ordering = ["-created_at"]
