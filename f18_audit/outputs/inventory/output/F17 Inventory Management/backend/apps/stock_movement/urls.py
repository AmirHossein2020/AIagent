from rest_framework.routers import DefaultRouter

from .views import StockMovementViewSet

router = DefaultRouter()
router.register("", StockMovementViewSet, basename="stock_movement")
urlpatterns = router.urls
