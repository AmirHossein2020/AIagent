from rest_framework import serializers

from .models import Customer
from apps.appointment.serializers import AppointmentSerializer


class CustomerSerializer(serializers.ModelSerializer):
    appointments = AppointmentSerializer(many=True, read_only=True)

    class Meta:
        model = Customer
        fields = ["id", "name", "email", "phone", "created_at", "appointments"]
        read_only_fields = ["id", "created_at", "appointments"]
