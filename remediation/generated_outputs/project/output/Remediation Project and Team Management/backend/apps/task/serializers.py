from rest_framework import serializers

from .models import Task
from apps.task_assignment.serializers import TaskAssignmentSerializer


class TaskSerializer(serializers.ModelSerializer):
    task_assignments = TaskAssignmentSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = ["id", "project", "title", "priority", "due_date", "status", "created_at", "task_assignments"]
        read_only_fields = ["id", "created_at", "task_assignments"]
