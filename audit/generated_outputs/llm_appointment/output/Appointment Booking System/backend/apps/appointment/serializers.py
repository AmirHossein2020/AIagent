from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointment
        fields = ["id", "start_time", "end_time", "status", "service", "staff_member", "customer", "created_at"]
        read_only_fields = ["id", "created_at"]
