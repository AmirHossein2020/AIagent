from rest_framework import serializers

from .models import TaskAssignment


class TaskAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskAssignment
        fields = ["id", "task", "team_member", "assigned_at", "created_at"]
        read_only_fields = ["id", "created_at"]
