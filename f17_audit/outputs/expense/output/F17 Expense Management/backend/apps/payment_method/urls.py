from rest_framework.routers import DefaultRouter

from .views import PaymentMethodViewSet

router = DefaultRouter()
router.register("", PaymentMethodViewSet, basename="payment_method")
urlpatterns = router.urls
