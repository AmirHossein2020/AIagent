from rest_framework import viewsets

from .models import Enrolment
from .serializers import EnrolmentSerializer


class EnrolmentViewSet(viewsets.ModelViewSet):
    queryset = Enrolment.objects.all()
    serializer_class = EnrolmentSerializer
