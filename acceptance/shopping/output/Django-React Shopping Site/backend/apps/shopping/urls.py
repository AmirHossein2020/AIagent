from rest_framework.routers import DefaultRouter

from .views import ShoppingViewSet

router = DefaultRouter()
router.register("", ShoppingViewSet, basename="shopping")
urlpatterns = router.urls
