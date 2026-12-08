"""Permissions RBAC par rôle utilisateur."""

from rest_framework.permissions import BasePermission

from apps.accounts.models import UserRole


class HasRolePermission(BasePermission):
    """Vérifie que l'utilisateur authentifié possède l'un des rôles autorisés."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.role in self.allowed_roles
        )


class IsStudent(HasRolePermission):
    allowed_roles = (UserRole.STUDENT,)


class IsContentEditor(HasRolePermission):
    allowed_roles = (UserRole.CONTENT_EDITOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)


class IsAdminRole(HasRolePermission):
    allowed_roles = (UserRole.ADMIN, UserRole.SUPER_ADMIN)


class IsSuperAdmin(HasRolePermission):
    allowed_roles = (UserRole.SUPER_ADMIN,)
