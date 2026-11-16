from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointment
        fields = ["id", "customer", "service", "staff_member", "starts_at", "ends_at", "status", "notes", "created_at"]
        read_only_fields = ["id", "created_at"]
