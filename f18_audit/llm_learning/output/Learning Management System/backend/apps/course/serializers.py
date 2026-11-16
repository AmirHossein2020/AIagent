from rest_framework import serializers

from .models import Course
from apps.enrolment.serializers import EnrolmentSerializer
from apps.lesson.serializers import LessonSerializer


class CourseSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)
    enrolments = EnrolmentSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = ["id", "title", "description", "created_at", "lessons", "enrolments"]
        read_only_fields = ["id", "created_at", "lessons", "enrolments"]
