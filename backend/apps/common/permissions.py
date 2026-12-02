from rest_framework.permissions import BasePermission


class _RolePermission(BasePermission):
    roles: tuple = ()

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.role in self.roles)


class IsCustomer(_RolePermission):
    roles = ("customer", "admin")


class IsCollector(_RolePermission):
    roles = ("collector", "admin")


class IsCourier(_RolePermission):
    roles = ("courier", "admin")


class IsWorker(_RolePermission):
    roles = ("collector", "courier", "admin")
