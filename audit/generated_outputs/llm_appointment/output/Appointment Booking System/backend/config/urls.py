from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/appointments/", include("apps.appointment.urls")),
    path("api/services/", include("apps.service.urls")),
    path("api/staff_members/", include("apps.staff_member.urls")),
    path("api/customers/", include("apps.customer.urls")),
]
