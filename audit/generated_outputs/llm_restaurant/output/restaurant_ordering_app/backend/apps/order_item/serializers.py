from rest_framework import serializers

from .models import OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["id", "order", "menu_item", "quantity", "unit_price", "created_at"]
        read_only_fields = ["id", "created_at"]
