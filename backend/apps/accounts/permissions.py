from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.throttling import ScopedRateThrottle


class IsAdminRole(BasePermission):
    """Allow access only to authenticated users with ADMIN role."""

    message = "Administrator privileges are required for this action."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_admin_role)


class IsCustomerRole(BasePermission):
    """Allow access only to authenticated users with CUSTOMER role."""

    message = "Customer account is required for this action."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.role_id is not None
            and user.role.name == "CUSTOMER"
        )


class IsAdminOrReadOnly(BasePermission):
    """Allow read-only access to anyone, write access only to ADMIN."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_admin_role)


class AuthRateThrottle(ScopedRateThrottle):
    scope = "auth"


class BookingRateThrottle(ScopedRateThrottle):
    scope = "booking"
