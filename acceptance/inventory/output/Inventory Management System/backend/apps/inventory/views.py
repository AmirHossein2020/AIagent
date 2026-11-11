from rest_framework import viewsets

from .models import Inventory
from .serializers import InventorySerializer


class InventoryViewSet(viewsets.ModelViewSet):
    queryset = Inventory.objects.order_by("-created_at")
    serializer_class = InventorySerializer
