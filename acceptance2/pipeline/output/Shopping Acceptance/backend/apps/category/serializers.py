from rest_framework import serializers

from .models import Category
from apps.product.serializers import ProductSerializer


class CategorySerializer(serializers.ModelSerializer):
    products = ProductSerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "created_at", "products"]
        read_only_fields = ["id", "created_at", "products"]
