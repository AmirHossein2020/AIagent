from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/courses/", include("apps.course.urls")),
    path("api/lessons/", include("apps.lesson.urls")),
    path("api/students/", include("apps.student.urls")),
    path("api/enrolments/", include("apps.enrolment.urls")),
]
