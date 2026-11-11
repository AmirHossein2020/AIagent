from rest_framework import serializers

from .models import Supplier
from apps.stock_movement.serializers import StockMovementSerializer


class SupplierSerializer(serializers.ModelSerializer):
    stock_movements = StockMovementSerializer(many=True, read_only=True)

    class Meta:
        model = Supplier
        fields = ["id", "name", "contact_info", "created_at", "stock_movements"]
        read_only_fields = ["id", "created_at", "stock_movements"]
