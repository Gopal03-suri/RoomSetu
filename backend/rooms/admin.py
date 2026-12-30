from django.contrib import admin
from .models import Room, Booking

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'price', 'created_at')
    search_fields = ('title', 'address', 'owner__username')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('room', 'user', 'start_date', 'end_date', 'status')
    list_filter = ('status', 'start_date')
    search_fields = ('room__title', 'user__username')
