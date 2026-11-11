from rest_framework.routers import DefaultRouter

from .views import SpendTypeViewSet

router = DefaultRouter()
router.register("", SpendTypeViewSet, basename="spend_type")
urlpatterns = router.urls
