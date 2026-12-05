"""URL configuration: admin, session auth and the generated API only."""

from django.contrib import admin
from django.urls import include, path

from common import auth_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/csrf/", auth_views.CsrfView.as_view()),
    path("api/auth/login/", auth_views.LoginView.as_view()),
    path("api/auth/logout/", auth_views.LogoutView.as_view()),
    path("api/auth/session/", auth_views.SessionView.as_view()),
    path("api/", include("apps.customers.urls")),
    path("api/", include("apps.orders.urls")),
]
