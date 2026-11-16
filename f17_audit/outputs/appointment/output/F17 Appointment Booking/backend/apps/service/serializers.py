from rest_framework import serializers

from .models import Service
from apps.appointment.serializers import AppointmentSerializer


class ServiceSerializer(serializers.ModelSerializer):
    appointments = AppointmentSerializer(many=True, read_only=True)

    class Meta:
        model = Service
        fields = ["id", "name", "duration_minutes", "price", "created_at", "appointments"]
        read_only_fields = ["id", "created_at", "appointments"]
