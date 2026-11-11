from rest_framework.routers import DefaultRouter

from .views import TaskAssignmentViewSet

router = DefaultRouter()
router.register("", TaskAssignmentViewSet, basename="task_assignment")
urlpatterns = router.urls
