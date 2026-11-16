from rest_framework import serializers

from .models import Assignment


class AssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = ["id", "task", "team_member", "assigned_at", "created_at"]
        read_only_fields = ["id", "created_at"]
