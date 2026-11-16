from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/categories/", include("apps.category.urls")),
    path("api/menu_items/", include("apps.menu_item.urls")),
    path("api/customers/", include("apps.customer.urls")),
    path("api/orders/", include("apps.order.urls")),
    path("api/order_items/", include("apps.order_item.urls")),
]
