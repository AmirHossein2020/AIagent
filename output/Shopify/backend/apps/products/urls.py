```python
# backend/apps/products/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('products/', views.ProductListAPIView.as_view(), name='product_list'),
    path('products/<int:pk>/', views.ProductDetailAPIView.as_view(), name='product_detail'),
    path('products/<int:pk>/reviews/', views.ProductReviewListAPIView.as_view(), name='product_reviews'),
    path('products/<int:pk>/reviews/<int:review_pk>/', views.ProductReviewDetailAPIView.as_view(), name='product_review_detail'),
]
```