from rest_framework import serializers

from .models import Category
from apps.menu_item.serializers import MenuItemSerializer


class CategorySerializer(serializers.ModelSerializer):
    menu_items = MenuItemSerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "description", "created_at", "menu_items"]
        read_only_fields = ["id", "created_at", "menu_items"]
