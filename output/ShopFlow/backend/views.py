from rest_framework.response import Response
from rest_framework.views import APIView
from django.http import JsonResponse

class ProductView(APIView):
    def get(self, request):
        products = [
            {'id': 1, 'name': 'Product 1', 'price': 10.99},
            {'id': 2, 'name': 'Product 2', 'price': 9.99},
            {'id': 3, 'name': 'Product 3', 'price': 12.99}
        ]
        return JsonResponse(products, safe=False)