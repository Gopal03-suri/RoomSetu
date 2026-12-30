from rest_framework import viewsets, filters, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from users.permissions import IsPropertyOwnerOrAdmin, IsRoommateOwnerOrAdmin, is_admin_user
from .models import Property, Roommate
from .serializers import PropertySerializer, RoommateSerializer


class PropertyViewSet(viewsets.ModelViewSet):
    queryset = Property.objects.all().order_by('-created_at')
    serializer_class = PropertySerializer
    permission_classes = [IsAuthenticated, IsPropertyOwnerOrAdmin]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'location', 'description', 'property_type', 'suitable_for']
    ordering_fields = ['rent', 'created_at', 'compatibility']

    def get_queryset(self):
        qs = Property.objects.select_related('owner').all().order_by('-created_at')
        if self.request.query_params.get('mine') == 'true':
            return qs.filter(owner=self.request.user)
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
            if is_admin_user(self.request.user) or str(owner_id) == str(self.request.user.id):
                qs = qs.filter(owner_id=owner_id)
            else:
                return qs.none()
        return qs

    def perform_create(self, serializer):
        # Always bind ownership to the verified authenticated user
        serializer.save(owner=self.request.user)

    @action(detail=True, methods=['post', 'patch'])
    def toggle_status(self, request, pk=None):
        prop = self.get_object()
        if not is_admin_user(request.user) and prop.owner_id != request.user.id:
            return Response(
                {'error': 'You do not have permission to update this property.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        prop.status = 'rented' if prop.status == 'available' else 'available'
        prop.save(update_fields=['status'])
        return Response({
            'id': prop.id,
            'status': prop.status,
            'message': f'Property marked as {prop.status}',
        }, status=status.HTTP_200_OK)


class RoommateViewSet(viewsets.ModelViewSet):
    queryset = Roommate.objects.select_related('user').all()
    serializer_class = RoommateSerializer
    permission_classes = [IsAuthenticated, IsRoommateOwnerOrAdmin]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['profession', 'user__city']
    ordering_fields = ['compatibility', 'age']

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
