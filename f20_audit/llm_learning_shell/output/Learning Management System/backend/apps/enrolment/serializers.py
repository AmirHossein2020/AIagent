from rest_framework import serializers

from .models import Enrolment


class EnrolmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrolment
        fields = ["id", "student", "course", "status", "created_at"]
        read_only_fields = ["id", "created_at"]
