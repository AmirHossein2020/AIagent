from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/products/", include("apps.product.urls")),
    path("api/suppliers/", include("apps.supplier.urls")),
    path("api/stock_movements/", include("apps.stock_movement.urls")),
]
