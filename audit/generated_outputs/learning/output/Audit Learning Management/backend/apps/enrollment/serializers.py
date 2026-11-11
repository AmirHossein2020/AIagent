from rest_framework import serializers

from .models import Enrollment


class EnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrollment
        fields = ["id", "course", "student", "status", "enrolled_at", "created_at"]
        read_only_fields = ["id", "created_at"]
