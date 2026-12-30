from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from users.permissions import IsAdminRole


def api_home(request):
    return JsonResponse({
        'status': 'ok',
        'message': 'RoomSetu API is running.',
        'version': '1.0',
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminRole])
def developer_stats(request):
    """Admin-only platform analytics and audit endpoint (401 unauthenticated, 403 non-admin)."""
    from users.models import User
    from properties.models import Property
    from chat.models import Chat
    from rooms.models import Booking
    from django.db.models import Sum, Count

    total_users = User.objects.count()
    tenants_count = User.objects.filter(role='tenant').count()
    owners_count = User.objects.filter(role='owner').count()
    agents_count = User.objects.filter(role='agent').count()

    total_listings = Property.objects.count()
    available_listings = Property.objects.filter(status='available').count()
    rented_listings = Property.objects.filter(status='rented').count()

    total_chats = Chat.objects.count()

    type_counts = list(Property.objects.values('property_type').annotate(count=Count('id')))
    property_type_chart = [{'name': c['property_type'], 'count': c['count']} for c in type_counts]

    audience_counts = list(Property.objects.values('suitable_for').annotate(count=Count('id')))
    audience_chart = [
        {'name': a['suitable_for'], 'value': a['count']}
        for a in audience_counts
        if a['suitable_for'] != 'All'
    ]

    rented_sum = Property.objects.filter(status='rented').aggregate(Sum('rent'))['rent__sum'] or 0

    listings_data = [
        {
            'id': p.id,
            'title': p.title,
            'location': p.location,
            'rent': p.rent,
            'deposit': p.deposit,
            'propertyType': p.property_type,
            'type': p.property_type,
            'suitableFor': p.suitable_for,
            'status': p.status,
            'ownerName': p.owner.get_full_name() or p.owner.username,
            'views': 0,
            'images': [p.image] if (p.image and p.image.startswith('http')) else [],
            'created_at': p.created_at.isoformat(),
        }
        for p in Property.objects.select_related('owner').all().order_by('-created_at')
    ]

    users_data = [
        {
            'id': u.id,
            'name': u.get_full_name() or u.username,
            'email': u.email,
            'role': u.role,
            'city': u.city or '',
        }
        for u in User.objects.all().order_by('-id')[:100]
    ]

    bookings_data = [
        {
            'id': b.id,
            'propertyTitle': b.room.title,
            'propertyType': 'Room',
            'tenantName': b.user.get_full_name() or b.user.username,
            'ownerName': b.room.owner.get_full_name() or b.room.owner.username,
            'rent': float(b.room.price),
            'date': b.start_date.isoformat(),
            'status': b.status,
        }
        for b in Booking.objects.select_related('room', 'room__owner', 'user').all().order_by('-created_at')[:50]
    ]

    return Response({
        'stats': {
            'totalUsers': total_users,
            'tenantsCount': tenants_count,
            'ownersCount': owners_count,
            'agentsCount': agents_count,
            'activeUsersToday': total_users,
            'totalListings': total_listings,
            'availableListingsCount': available_listings,
            'rentedListingsCount': rented_listings,
            'totalBookings': Booking.objects.count(),
            'acceptedBookings': Booking.objects.filter(status='accepted').count(),
            'totalPropertiesBookedOrRented': rented_listings,
            'totalChats': total_chats,
            'totalRentalVolume': rented_sum,
            'propertyTypeChartData': property_type_chart,
            'audienceChartData': audience_chart,
        },
        'listings': listings_data,
        'users': users_data,
        'bookings': bookings_data,
    })


urlpatterns = [
    path('', api_home, name='api_home'),
    path('admin/', admin.site.urls),
    path('api/auth/', include('auth.urls')),
    path('api/users/', include('users.urls')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/developer/stats/', developer_stats, name='developer_stats'),
    path('api/', include('properties.urls')),
    path('api/', include('chat.urls')),
    path('api/', include('rooms.urls')),
]
