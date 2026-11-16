from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/projects/", include("apps.project.urls")),
    path("api/tasks/", include("apps.task.urls")),
    path("api/team_members/", include("apps.team_member.urls")),
    path("api/assignments/", include("apps.assignment.urls")),
]
