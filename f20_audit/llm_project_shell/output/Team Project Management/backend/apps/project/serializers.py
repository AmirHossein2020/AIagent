from rest_framework import serializers

from .models import Project
from apps.task.serializers import TaskSerializer


class ProjectSerializer(serializers.ModelSerializer):
    tasks = TaskSerializer(many=True, read_only=True)

    class Meta:
        model = Project
        fields = ["id", "name", "description", "status", "created_at", "tasks"]
        read_only_fields = ["id", "created_at", "tasks"]
