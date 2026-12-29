"""REST API URLs for transactions and categories."""

from rest_framework.routers import DefaultRouter

from .views import (
    ExpenseCategoryViewSet,
    IncomeCategoryViewSet,
    TransactionTagViewSet,
    TransactionViewSet,
)

router = DefaultRouter()
router.register("income-categories", IncomeCategoryViewSet, basename="income-category")
router.register("expense-categories", ExpenseCategoryViewSet, basename="expense-category")
router.register("tags", TransactionTagViewSet, basename="transaction-tag")
router.register("", TransactionViewSet, basename="transaction")

urlpatterns = router.urls
