from rest_framework import permissions
from users.permissions import is_admin_user
from .models import Booking


class IsOwnerOrAdmin(permissions.BasePermission):
    """Allow booking tenant, room owner, or admin only."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if is_admin_user(request.user):
            return True
        if isinstance(obj, Booking):
            if request.method in permissions.SAFE_METHODS:
                return obj.user_id == request.user.id or obj.room.owner_id == request.user.id
            if request.method in ('PATCH', 'PUT'):
                return obj.room.owner_id == request.user.id or obj.user_id == request.user.id
            return obj.user_id == request.user.id
        return False
