from rest_framework import serializers

from .models import Task
from apps.assignment.serializers import AssignmentSerializer


class TaskSerializer(serializers.ModelSerializer):
    assignments = AssignmentSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = ["id", "title", "description", "priority", "due_date", "project", "created_at", "assignments"]
        read_only_fields = ["id", "created_at", "assignments"]
