from rest_framework import permissions
from .models import Booking

class IsOwnerOrAdmin(permissions.BasePermission):
    """Allow object owners or staff users to edit/delete."""

    def has_object_permission(self, request, view, obj):
        # Safe methods are allowed for any authenticated user
        if request.method in permissions.SAFE_METHODS:
            return True
        # For Booking objects, allow owner or admin staff
        if isinstance(obj, Booking):
            return obj.user == request.user or request.user.is_staff
        # Fallback: allow staff only
        return request.user.is_staff
