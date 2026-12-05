"""Explicit serializers: every writable field is a decision, not a default."""

from rest_framework import serializers

from .models import Customer



class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "name", "owner", "tenant"]
        read_only_fields = ["owner", "tenant"]

