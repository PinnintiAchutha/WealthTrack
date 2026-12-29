"""Root URL configuration for WealthTrack."""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from authentication.views import landing_view


def healthcheck_view(_request):
    """Lightweight local healthcheck endpoint."""
    return JsonResponse({"status": "ok", "service": "WealthTrack"})


urlpatterns = [
    path("", landing_view, name="landing"),
    path("health/", healthcheck_view, name="healthcheck"),
    path("dj-admin/", admin.site.urls),
    path("auth/", include("authentication.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("accounts/", include("accounts.urls")),
    path("transactions/", include("transactions.urls")),
    path("income/", include("income.urls")),
    path("expenses/", include("expenses.urls")),
    path("budgets/", include("budgets.urls")),
    path("savings/", include("savings.urls")),
    path("investments/", include("investments.urls")),
    path("loans/", include("loans.urls")),
    path("recurring/", include("recurring.urls")),
    path("analytics/", include("analytics.urls")),
    path("forecasting/", include("forecasting.urls")),
    path("reports/", include("reports.urls")),
    path("notifications/", include("notifications.urls")),
    path("audit/", include("audit.urls")),
    path("administration/", include("administration.urls")),
    path("tools/", include("core.urls")),
    # Internal REST API v1
    path("api/v1/calculators/", include("core.api_urls")),
    path("api/v1/auth/", include("authentication.api_urls")),
    path("api/v1/accounts/", include("accounts.api_urls")),
    path("api/v1/transactions/", include("transactions.api_urls")),
    path("api/v1/income/", include("income.api_urls")),
    path("api/v1/expenses/", include("expenses.api_urls")),
    path("api/v1/budgets/", include("budgets.api_urls")),
    path("api/v1/savings/", include("savings.api_urls")),
    path("api/v1/investments/", include("investments.api_urls")),
    path("api/v1/loans/", include("loans.api_urls")),
    path("api/v1/recurring/", include("recurring.api_urls")),
    path("api/v1/dashboard/", include("dashboard.api_urls")),
    path("api/v1/analytics/", include("analytics.api_urls")),
    path("api/v1/forecasting/", include("forecasting.api_urls")),
    path("api/v1/reports/", include("reports.api_urls")),
    path("api/v1/notifications/", include("notifications.api_urls")),
    path("api/v1/audit/", include("audit.api_urls")),
    path("api/v1/admin/", include("administration.api_urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
