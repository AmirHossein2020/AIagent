from rest_framework import serializers

from .models import Cart
from apps.cart_item.serializers import CartItemSerializer


class CartSerializer(serializers.ModelSerializer):
    cart_items = CartItemSerializer(many=True, read_only=True)

    class Meta:
        model = Cart
        fields = ["id", "is_active", "created_at", "cart_items"]
        read_only_fields = ["id", "created_at", "cart_items"]
