from rest_framework import serializers

from .models import Member
from apps.loan.serializers import LoanSerializer


class MemberSerializer(serializers.ModelSerializer):
    loans = LoanSerializer(many=True, read_only=True)

    class Meta:
        model = Member
        fields = ["id", "name", "membership_date", "created_at", "loans"]
        read_only_fields = ["id", "created_at", "loans"]
