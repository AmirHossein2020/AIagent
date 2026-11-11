from rest_framework import serializers

from .models import SpendEntry


class SpendEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = SpendEntry
        fields = ["id", "amount", "occurred_at", "spend_type", "payment_method", "created_at"]
        read_only_fields = ["id", "created_at"]
