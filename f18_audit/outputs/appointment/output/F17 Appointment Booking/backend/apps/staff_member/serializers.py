from rest_framework import serializers

from .models import StaffMember
from apps.appointment.serializers import AppointmentSerializer


class StaffMemberSerializer(serializers.ModelSerializer):
    appointments = AppointmentSerializer(many=True, read_only=True)

    class Meta:
        model = StaffMember
        fields = ["id", "name", "email", "created_at", "appointments"]
        read_only_fields = ["id", "created_at", "appointments"]
