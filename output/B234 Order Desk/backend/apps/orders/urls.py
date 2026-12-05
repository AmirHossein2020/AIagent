"""Routes: one path per generated endpoint, and nothing else."""

from django.urls import path

from . import views

urlpatterns = [
    path("order/", views.OrderList.as_view()),
    path("order/<int:pk>/", views.OrderDetail.as_view()),
    path("order/", views.OrderDetail.as_view()),
    path("order/<int:pk>/transitions/ship/", views.OrderShipTransition.as_view()),
]

