from rest_framework import permissions


class IsActiveStaff(permissions.BasePermission):
    """Разрешение: только аутентифицированные активные сотрудники."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_staff)
