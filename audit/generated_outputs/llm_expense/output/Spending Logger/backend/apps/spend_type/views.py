from rest_framework import viewsets

from .models import SpendType
from .serializers import SpendTypeSerializer


class SpendTypeViewSet(viewsets.ModelViewSet):
    queryset = SpendType.objects.all()
    serializer_class = SpendTypeSerializer
