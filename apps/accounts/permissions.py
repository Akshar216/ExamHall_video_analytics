from rest_framework import permissions
from .models import UserRole


class IsAdmin(permissions.BasePermission):
    """Allows access only to users with the ADMIN role or superusers."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            (request.user.role == UserRole.ADMIN or request.user.is_superuser)
        )


class IsInvestigator(permissions.BasePermission):
    """Allows access to users with INVESTIGATOR or ADMIN roles."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            (request.user.role in [UserRole.INVESTIGATOR, UserRole.ADMIN] or request.user.is_superuser)
        )


class IsOperator(permissions.BasePermission):
    """Allows access to users with OPERATOR or ADMIN roles."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            (request.user.role in [UserRole.OPERATOR, UserRole.ADMIN] or request.user.is_superuser)
        )


class IsAdminOrReadOnly(permissions.BasePermission):
    """Allows write operations to admins only, read operations to authenticated users."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.role == UserRole.ADMIN or request.user.is_superuser


class IsInvestigatorOrReadOnly(permissions.BasePermission):
    """Allows write/mutation operations to investigators and admins, read to any authenticated user."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.role in [UserRole.INVESTIGATOR, UserRole.ADMIN] or request.user.is_superuser
