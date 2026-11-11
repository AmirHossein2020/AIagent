from rest_framework import serializers

from .models import TeamMember
from apps.task_assignment.serializers import TaskAssignmentSerializer


class TeamMemberSerializer(serializers.ModelSerializer):
    task_assignments = TaskAssignmentSerializer(many=True, read_only=True)

    class Meta:
        model = TeamMember
        fields = ["id", "name", "email", "role", "created_at", "task_assignments"]
        read_only_fields = ["id", "created_at", "task_assignments"]
