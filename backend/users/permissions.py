"""
Role-based and ownership-based DRF permission classes for RoomSetu.
Returns HTTP 401 for unauthenticated users (handled by DRF IsAuthenticated)
and HTTP 403 for authenticated users lacking the required role or ownership.
"""

from rest_framework import permissions


def get_user_role(user) -> str:
    if not user or not user.is_authenticated:
        return ''
    role = str(getattr(user, 'role', '') or '').strip().lower()
    if role == 'developer':
        return 'admin'
    return role


def is_admin_user(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    return get_user_role(user) == 'admin'


class IsAdminRole(permissions.BasePermission):
    message = 'Admin access is required for this resource.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and is_admin_user(request.user))


class IsOwnerOrAgentOrAdmin(permissions.BasePermission):
    message = 'Only property owners, agents, or admins can perform this action.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and get_user_role(request.user) in ('owner', 'agent', 'admin')
        )


class IsSelfOrAdmin(permissions.BasePermission):
    message = 'You can only access or modify your own account.'

    def has_object_permission(self, request, view, obj):
        if is_admin_user(request.user):
            return True
        return obj.pk == request.user.pk


class IsPropertyOwnerOrAdmin(permissions.BasePermission):
    message = 'You do not have permission to modify this property.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return get_user_role(request.user) in ('owner', 'agent', 'admin')

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        if is_admin_user(request.user):
            return True
        return getattr(obj, 'owner_id', None) == request.user.id


class IsRoommateOwnerOrAdmin(permissions.BasePermission):
    message = 'You can only modify your own roommate profile.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        if is_admin_user(request.user):
            return True
        return getattr(obj, 'user_id', None) == request.user.id


class IsChatParticipantOrAdmin(permissions.BasePermission):
    message = 'You are not a participant in this conversation.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if is_admin_user(request.user):
            return True
        return obj.participants.filter(id=request.user.id).exists()


class IsMessageSenderOrParticipantOrAdmin(permissions.BasePermission):
    message = 'You do not have access to this message.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if is_admin_user(request.user):
            return True
        if request.method in permissions.SAFE_METHODS:
            return obj.chat.participants.filter(id=request.user.id).exists()
        return obj.sender_id == request.user.id
