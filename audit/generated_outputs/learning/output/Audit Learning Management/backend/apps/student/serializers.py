from rest_framework import serializers

from .models import Student
from apps.enrollment.serializers import EnrollmentSerializer


class StudentSerializer(serializers.ModelSerializer):
    enrollments = EnrollmentSerializer(many=True, read_only=True)

    class Meta:
        model = Student
        fields = ["id", "name", "email", "created_at", "enrollments"]
        read_only_fields = ["id", "created_at", "enrollments"]
