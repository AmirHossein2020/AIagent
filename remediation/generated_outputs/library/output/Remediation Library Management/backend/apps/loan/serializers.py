from rest_framework import serializers

from .models import Loan


class LoanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Loan
        fields = ["id", "book", "member", "borrowed_at", "due_at", "returned_at", "created_at"]
        read_only_fields = ["id", "created_at"]
