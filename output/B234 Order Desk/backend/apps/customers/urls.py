"""Routes: one path per generated endpoint, and nothing else."""

from django.urls import path

from . import views

urlpatterns = [
    path("customer/", views.CustomerList.as_view()),
    path("customer/<int:pk>/", views.CustomerDetail.as_view()),
    path("customer/", views.CustomerDetail.as_view()),
]

