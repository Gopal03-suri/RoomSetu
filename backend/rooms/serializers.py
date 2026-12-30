from rest_framework import serializers
from .models import Room, Booking
from users.models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'role', 'avatar', 'city', 'phone')

class RoomSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    owner_id = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), write_only=True, source='owner')

    class Meta:
        model = Room
        fields = ('id', 'title', 'description', 'price', 'address', 'owner', 'owner_id', 'created_at', 'updated_at')
        read_only_fields = ('created_at', 'updated_at')

class BookingSerializer(serializers.ModelSerializer):
    room = serializers.PrimaryKeyRelatedField(queryset=Room.objects.all())
    user = UserSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), write_only=True, source='user')

    class Meta:
        model = Booking
        fields = ('id', 'room', 'user', 'user_id', 'start_date', 'end_date', 'status', 'created_at', 'updated_at')
        read_only_fields = ('created_at', 'updated_at')
