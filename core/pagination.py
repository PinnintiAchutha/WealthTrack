"""Pagination classes for WealthTrack REST APIs."""

from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    """Default pagination with configurable page size."""

    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100


class LargeResultsSetPagination(PageNumberPagination):
    """Pagination for analytics and report tables."""

    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 500
