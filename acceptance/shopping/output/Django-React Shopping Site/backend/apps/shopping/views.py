from rest_framework import viewsets

from .models import Shopping
from .serializers import ShoppingSerializer


class ShoppingViewSet(viewsets.ModelViewSet):
    queryset = Shopping.objects.order_by("-created_at")
    serializer_class = ShoppingSerializer
