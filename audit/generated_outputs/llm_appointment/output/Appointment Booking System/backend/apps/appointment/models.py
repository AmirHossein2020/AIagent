from django.db import models


class Appointment(models.Model):
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(max_length=200, choices=[("pending", "pending"), ("confirmed", "confirmed"), ("cancelled", "cancelled")])
    service = models.ForeignKey("service.Service", on_delete=models.CASCADE, related_name="appointments")
    staff_member = models.ForeignKey("staff_member.StaffMember", on_delete=models.CASCADE, related_name="appointments")
    customer = models.ForeignKey("customer.Customer", on_delete=models.CASCADE, related_name="appointments")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.status) or f"Appointment {self.pk}"

    class Meta:
        ordering = ["-created_at"]
