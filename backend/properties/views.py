from rest_framework import viewsets, filters, status
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action
from rest_framework.response import Response
from users.models import User
from .models import Property, Roommate
from .serializers import PropertySerializer, RoommateSerializer

class PropertyViewSet(viewsets.ModelViewSet):
    queryset = Property.objects.all().order_by('-created_at')
    serializer_class = PropertySerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'location', 'description', 'property_type', 'suitable_for']
    ordering_fields = ['rent', 'created_at', 'compatibility']

    def get_queryset(self):
        qs = Property.objects.all().order_by('-created_at')
        status_param = self.request.query_params.get('status')
        if status_param and status_param != 'All':
            qs = qs.filter(status=status_param)
        prop_type = self.request.query_params.get('property_type')
        if prop_type and prop_type != 'All':
            qs = qs.filter(property_type=prop_type)
        suitable = self.request.query_params.get('suitable_for')
        if suitable and suitable != 'All':
            qs = qs.filter(suitable_for=suitable)
        owner_id = self.request.query_params.get('owner')
        if owner_id:
            qs = qs.filter(owner_id=owner_id)
        return qs

    def perform_create(self, serializer):
        if self.request.user and self.request.user.is_authenticated:
            serializer.save(owner=self.request.user)
        else:
            owner = User.objects.filter(role='owner').first() or User.objects.first()
            serializer.save(owner=owner)

    @action(detail=True, methods=['post', 'patch'])
    def toggle_status(self, request, pk=None):
        prop = self.get_object()
        prop.status = 'rented' if prop.status == 'available' else 'available'
        prop.save()
        return Response({
            'id': prop.id,
            'status': prop.status,
            'message': f'Property marked as {prop.status}'
        }, status=status.HTTP_200_OK)

class RoommateViewSet(viewsets.ModelViewSet):
    queryset = Roommate.objects.all()
    serializer_class = RoommateSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['profession', 'user__city']
    ordering_fields = ['compatibility', 'age']
