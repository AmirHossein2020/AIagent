from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/expenses/", include("apps.expense.urls")),
    path("api/categories/", include("apps.category.urls")),
    path("api/payment_methods/", include("apps.payment_method.urls")),
]
