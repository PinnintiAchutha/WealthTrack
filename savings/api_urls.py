"""REST API URLs for savings."""

from rest_framework.routers import DefaultRouter

from .views import SavingsGoalViewSet

router = DefaultRouter()
router.register("", SavingsGoalViewSet, basename="savings-goal")

urlpatterns = router.urls
