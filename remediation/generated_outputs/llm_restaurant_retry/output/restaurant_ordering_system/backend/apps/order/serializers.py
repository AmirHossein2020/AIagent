from rest_framework import serializers

from .models import Order
from apps.order_item.serializers import OrderItemSerializer


class OrderSerializer(serializers.ModelSerializer):
    order_items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "customer", "status", "order_date", "created_at", "order_items"]
        read_only_fields = ["id", "created_at", "order_items"]
