"""REST API URLs for audit."""

from rest_framework.routers import DefaultRouter

from .views import AuditLogViewSet, UserActivityViewSet

router = DefaultRouter()
router.register("logs", AuditLogViewSet, basename="audit-log")
router.register("activity", UserActivityViewSet, basename="activity-log")

urlpatterns = router.urls
