from django.db.models import Q
from rest_framework import viewsets, permissions
from users.permissions import IsPropertyOwnerOrAdmin, is_admin_user
from .models import Room, Booking
from .serializers import RoomSerializer, BookingSerializer
from .permissions import IsOwnerOrAdmin


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.select_related('owner').all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated, IsPropertyOwnerOrAdmin]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.select_related('room', 'room__owner', 'user').all()
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        if is_admin_user(self.request.user):
            return Booking.objects.select_related('room', 'room__owner', 'user').all()
        return Booking.objects.select_related('room', 'room__owner', 'user').filter(
            Q(user=self.request.user) | Q(room__owner=self.request.user)
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, status='pending')
