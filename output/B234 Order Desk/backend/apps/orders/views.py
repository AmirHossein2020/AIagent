"""Explicit API views: one class per resource, one method per approved verb."""

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.pagination import paginate_params

from . import services
from .serializers import OrderSerializer



class OrderList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page, page_size = paginate_params(request)
        count, rows = services.list_order(request.user, page=page, page_size=page_size)
        return Response({"count": count, "results": OrderSerializer(rows, many=True).data})

    def post(self, request):
        serializer = OrderSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        instance = services.create_order(request.user, serializer.validated_data)
        return Response(OrderSerializer(instance).data, status=status.HTTP_201_CREATED)


class OrderDetail(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        instance = services.get_order(request.user, pk)
        return Response(OrderSerializer(instance).data)

    def patch(self, request, pk):
        instance = services.get_order(request.user, pk)
        serializer = OrderSerializer(instance, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        instance = services.update_order(request.user, pk, serializer.validated_data)
        return Response(OrderSerializer(instance).data)


class OrderShipTransition(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        instance = services.transition_order(request.user, pk, "ship")
        return Response(OrderSerializer(instance).data)

