from rest_framework.routers import DefaultRouter

from .views import SpendEntryViewSet

router = DefaultRouter()
router.register("", SpendEntryViewSet, basename="spend_entry")
urlpatterns = router.urls
