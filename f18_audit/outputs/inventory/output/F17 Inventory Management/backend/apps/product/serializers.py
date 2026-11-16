from rest_framework import serializers

from .models import Product
from apps.stock_movement.serializers import StockMovementSerializer


class ProductSerializer(serializers.ModelSerializer):
    stock_movements = StockMovementSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ["id", "sku", "price", "quantity", "created_at", "stock_movements"]
        read_only_fields = ["id", "created_at", "stock_movements"]
