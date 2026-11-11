from rest_framework import serializers

from .models import PaymentMethod
from apps.spend_entry.serializers import SpendEntrySerializer


class PaymentMethodSerializer(serializers.ModelSerializer):
    spend_entries = SpendEntrySerializer(many=True, read_only=True)

    class Meta:
        model = PaymentMethod
        fields = ["id", "name", "created_at", "spend_entries"]
        read_only_fields = ["id", "created_at", "spend_entries"]
