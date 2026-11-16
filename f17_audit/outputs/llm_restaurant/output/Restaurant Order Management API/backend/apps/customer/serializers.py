from rest_framework import serializers

from .models import Customer
from apps.order.serializers import OrderSerializer


class CustomerSerializer(serializers.ModelSerializer):
    orders = OrderSerializer(many=True, read_only=True)

    class Meta:
        model = Customer
        fields = ["id", "name", "email", "phone", "created_at", "orders"]
        read_only_fields = ["id", "created_at", "orders"]
