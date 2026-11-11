from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/categories/", include("apps.category.urls")),
    path("api/products/", include("apps.product.urls")),
    path("api/carts/", include("apps.cart.urls")),
    path("api/cart_items/", include("apps.cart_item.urls")),
    path("api/orders/", include("apps.order.urls")),
    path("api/order_items/", include("apps.order_item.urls")),
]
