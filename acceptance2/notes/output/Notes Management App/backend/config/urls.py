from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/notes/", include("apps.note.urls")),
    path("api/tags/", include("apps.tag.urls")),
]
