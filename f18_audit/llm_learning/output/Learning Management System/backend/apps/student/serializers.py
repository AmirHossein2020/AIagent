from rest_framework import serializers

from .models import Student
from apps.enrolment.serializers import EnrolmentSerializer


class StudentSerializer(serializers.ModelSerializer):
    enrolments = EnrolmentSerializer(many=True, read_only=True)

    class Meta:
        model = Student
        fields = ["id", "name", "email", "created_at", "enrolments"]
        read_only_fields = ["id", "created_at", "enrolments"]
