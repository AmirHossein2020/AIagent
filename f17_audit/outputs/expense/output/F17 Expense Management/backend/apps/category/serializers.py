from rest_framework import serializers

from .models import Category
from apps.expense.serializers import ExpenseSerializer


class CategorySerializer(serializers.ModelSerializer):
    expenses = ExpenseSerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "created_at", "expenses"]
        read_only_fields = ["id", "created_at", "expenses"]
