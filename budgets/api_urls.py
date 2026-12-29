"""REST API URLs for budgets."""

from rest_framework.routers import DefaultRouter

from .views import BudgetAlertViewSet, BudgetViewSet

router = DefaultRouter()
router.register("alerts", BudgetAlertViewSet, basename="budget-alert")
router.register("", BudgetViewSet, basename="budget")

urlpatterns = router.urls
