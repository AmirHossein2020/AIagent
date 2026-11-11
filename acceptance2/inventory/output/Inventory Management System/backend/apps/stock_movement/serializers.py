from rest_framework import serializers

from .models import StockMovement


class StockMovementSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockMovement
        fields = ["id", "product", "supplier", "quantity", "movement_type", "timestamp", "created_at"]
        read_only_fields = ["id", "created_at"]
