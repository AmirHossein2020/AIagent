from rest_framework import serializers

from .models import PaymentMethod
from apps.expense.serializers import ExpenseSerializer


class PaymentMethodSerializer(serializers.ModelSerializer):
    expenses = ExpenseSerializer(many=True, read_only=True)

    class Meta:
        model = PaymentMethod
        fields = ["id", "name", "details", "created_at", "expenses"]
        read_only_fields = ["id", "created_at", "expenses"]
