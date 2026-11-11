from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/authors/", include("apps.author.urls")),
    path("api/books/", include("apps.book.urls")),
    path("api/members/", include("apps.member.urls")),
    path("api/loans/", include("apps.loan.urls")),
]
