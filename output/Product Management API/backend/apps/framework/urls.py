from rest_framework.routers import DefaultRouter

from .views import FrameworkViewSet

router = DefaultRouter()
router.register("", FrameworkViewSet, basename="framework")
urlpatterns = router.urls
