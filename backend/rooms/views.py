from rest_framework import viewsets, permissions
from .models import Room, Booking
from .serializers import RoomSerializer, BookingSerializer
from .permissions import IsOwnerOrAdmin

class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated]
    # You can add filtering, searching, pagination here if needed

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
