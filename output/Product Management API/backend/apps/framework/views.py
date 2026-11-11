from rest_framework import viewsets

from .models import Framework
from .serializers import FrameworkSerializer


class FrameworkViewSet(viewsets.ModelViewSet):
    queryset = Framework.objects.order_by("-created_at")
    serializer_class = FrameworkSerializer
