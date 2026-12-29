"""Role-based and object-level permissions for WealthTrack."""

from typing import Any

from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView


class IsOwnerOrAdmin(permissions.BasePermission):
    """Allow access only to the resource owner or an admin user."""

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if getattr(request.user, "role", "") == "admin" or request.user.is_superuser:
            return True
        owner = getattr(obj, "user", None)
        return owner == request.user


class IsAdminRole(permissions.BasePermission):
    """Allow access only to users with the admin role or superuser status."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (getattr(request.user, "role", "") == "admin" or request.user.is_superuser)
        )


class IsAdvisorOrAdmin(permissions.BasePermission):
    """Allow access to financial advisors and admins."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                getattr(request.user, "role", "") in {"admin", "advisor"}
                or request.user.is_superuser
            )
        )
