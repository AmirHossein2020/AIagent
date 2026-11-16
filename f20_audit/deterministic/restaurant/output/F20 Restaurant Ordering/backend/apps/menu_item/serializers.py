from rest_framework import serializers

from .models import MenuItem
from apps.order_item.serializers import OrderItemSerializer


class MenuItemSerializer(serializers.ModelSerializer):
    order_items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = MenuItem
        fields = ["id", "name", "price", "category", "available", "created_at", "order_items"]
        read_only_fields = ["id", "created_at", "order_items"]
