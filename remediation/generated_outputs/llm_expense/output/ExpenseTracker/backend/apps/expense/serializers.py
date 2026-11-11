from rest_framework import serializers

from .models import Expense


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ["id", "description", "amount", "spent_date", "recorded_at", "category", "payment_method", "created_at"]
        read_only_fields = ["id", "created_at"]
