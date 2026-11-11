from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/spend_entries/", include("apps.spend_entry.urls")),
    path("api/spend_types/", include("apps.spend_type.urls")),
    path("api/payment_methods/", include("apps.payment_method.urls")),
]
