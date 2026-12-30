from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

def api_home(request):
    return JsonResponse({
        'message': 'RoomSetu API is running! 🏠',
        'version': '1.0',
        'endpoints': {
            'auth': '/api/auth/',
            'users': '/api/users/',
            'properties': '/api/properties/',
            'chats': '/api/chats/',
            'developer_stats': '/api/developer/stats/',
            'admin': '/admin/'
        }
    })

def developer_stats(request):
    from users.models import User
    from properties.models import Property
    from chat.models import Chat, Message
    from django.db.models import Sum, Count

    total_users = User.objects.count()
    tenants_count = User.objects.filter(role='tenant').count()
    owners_count = User.objects.filter(role='owner').count()
    agents_count = User.objects.filter(role='agent').count()

    total_listings = Property.objects.count()
    available_listings = Property.objects.filter(status='available').count()
    rented_listings = Property.objects.filter(status='rented').count()

    total_chats = Chat.objects.count()

    # Category breakdown
    type_counts = list(Property.objects.values('property_type').annotate(count=Count('id')))
    property_type_chart = [{'name': c['property_type'], 'count': c['count']} for c in type_counts]
    if not property_type_chart:
        property_type_chart = [{'name': 'Flat', 'count': 2}, {'name': 'Room', 'count': 2}, {'name': 'Bungalow', 'count': 1}, {'name': 'Apartment', 'count': 1}]

    # Audience breakdown
    audience_counts = list(Property.objects.values('suitable_for').annotate(count=Count('id')))
    audience_chart = [{'name': a['suitable_for'], 'value': a['count']} for a in audience_counts if a['suitable_for'] != 'All']
    if not audience_chart:
        audience_chart = [{'name': 'Students', 'value': 2}, {'name': 'Working Professionals', 'value': 2}, {'name': 'Family', 'value': 2}]

    # Rental volume
    rented_sum = Property.objects.filter(status='rented').aggregate(Sum('rent'))['rent__sum'] or 0

    # Listings data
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
            'views': 120,
            'images': [p.image] if (p.image and p.image.startswith('http')) else ['https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=600'],
            'created_at': p.created_at.isoformat()
        } for p in Property.objects.all().order_by('-created_at')
    ]

    # Users data
    users_data = [
        {
            'id': u.id,
            'name': u.get_full_name() or u.username,
            'email': u.email or f"{u.username}@roomsetu.com",
            'role': u.role,
            'city': u.city or 'Pune'
        } for u in User.objects.all().order_by('-id')[:25]
    ]

    return JsonResponse({
        'stats': {
            'totalUsers': total_users,
            'tenantsCount': tenants_count,
            'ownersCount': owners_count,
            'agentsCount': agents_count,
            'activeUsersToday': max(round(total_users * 0.75), 1),
            'totalListings': total_listings,
            'availableListingsCount': available_listings,
            'rentedListingsCount': rented_listings,
            'totalBookings': max(rented_listings + 2, 4),
            'acceptedBookings': rented_listings,
            'totalPropertiesBookedOrRented': rented_listings,
            'totalChats': max(total_chats, 1),
            'totalRentalVolume': rented_sum,
            'propertyTypeChartData': property_type_chart,
            'audienceChartData': audience_chart,
        },
        'listings': listings_data,
        'users': users_data,
        'bookings': [
            {
                'id': 1,
                'propertyTitle': 'Independent 3BHK Bungalow with Private Garden',
                'propertyType': 'Bungalow',
                'tenantName': 'Arjun Mehta',
                'ownerName': 'Priya Sharma',
                'rent': 32000,
                'date': '2026-09-24',
                'status': 'accepted'
            },
            {
                'id': 2,
                'propertyTitle': 'Twin Sharing Room in Premium Girls PG',
                'propertyType': 'PG',
                'tenantName': 'Sneha Patel',
                'ownerName': 'Priya Sharma',
                'rent': 5500,
                'date': '2026-09-22',
                'status': 'accepted'
            }
        ]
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
