from rest_framework.routers import DefaultRouter

from .views import OrderItemViewSet

router = DefaultRouter()
router.register("", OrderItemViewSet, basename="order_item")
urlpatterns = router.urls
