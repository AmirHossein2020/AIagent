from rest_framework import serializers

from .models import Course
from apps.enrollment.serializers import EnrollmentSerializer
from apps.lesson.serializers import LessonSerializer


class CourseSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)
    enrollments = EnrollmentSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = ["id", "title", "description", "created_at", "lessons", "enrollments"]
        read_only_fields = ["id", "created_at", "lessons", "enrollments"]
