from rest_framework import viewsets

from .models import SpendEntry
from .serializers import SpendEntrySerializer


class SpendEntryViewSet(viewsets.ModelViewSet):
    queryset = SpendEntry.objects.all()
    serializer_class = SpendEntrySerializer
