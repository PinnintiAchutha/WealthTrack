"""REST API URLs for investments."""

from rest_framework.routers import DefaultRouter

from .views import InvestmentViewSet

router = DefaultRouter()
router.register("", InvestmentViewSet, basename="investment")

urlpatterns = router.urls
