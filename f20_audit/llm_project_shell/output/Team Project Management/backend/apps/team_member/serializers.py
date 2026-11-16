from rest_framework import serializers

from .models import TeamMember
from apps.assignment.serializers import AssignmentSerializer


class TeamMemberSerializer(serializers.ModelSerializer):
    assignments = AssignmentSerializer(many=True, read_only=True)

    class Meta:
        model = TeamMember
        fields = ["id", "first_name", "last_name", "email", "created_at", "assignments"]
        read_only_fields = ["id", "created_at", "assignments"]
