"""Explicit API views: one class per resource, one method per approved verb."""

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.pagination import paginate_params

from . import services
from .serializers import CustomerSerializer



class CustomerList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page, page_size = paginate_params(request)
        count, rows = services.list_customer(request.user, page=page, page_size=page_size)
        return Response({"count": count, "results": CustomerSerializer(rows, many=True).data})

    def post(self, request):
        serializer = CustomerSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        instance = services.create_customer(request.user, serializer.validated_data)
        return Response(CustomerSerializer(instance).data, status=status.HTTP_201_CREATED)


class CustomerDetail(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        instance = services.get_customer(request.user, pk)
        return Response(CustomerSerializer(instance).data)

