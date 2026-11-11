from rest_framework import serializers

from .models import Product
from apps.cart_item.serializers import CartItemSerializer
from apps.order_item.serializers import OrderItemSerializer


class ProductSerializer(serializers.ModelSerializer):
    cart_items = CartItemSerializer(many=True, read_only=True)
    order_items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "description", "price", "category", "created_at", "cart_items", "order_items"]
        read_only_fields = ["id", "created_at", "cart_items", "order_items"]
