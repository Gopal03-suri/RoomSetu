import logging
import secrets
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import login, logout
from .models import User
from .serializers import (
    UserSerializer,
    UserSelfUpdateSerializer,
    LoginSerializer,
    SignupSerializer,
    SELF_REGISTER_ROLES,
)
from .permissions import IsAdminRole, IsSelfOrAdmin, is_admin_user
from .firebase_admin import verify_firebase_token

logger = logging.getLogger(__name__)


def _extract_bearer_token(request):
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header.split(' ', 1)[1].strip()
    return None


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token), str(refresh)


def _unique_username(base: str) -> str:
    clean = ''.join(ch for ch in (base or 'user').lower() if ch.isalnum() or ch == '_')[:30] or 'user'
    username = clean
    counter = 1
    while User.objects.filter(username=username).exists():
        username = f'{clean}{counter}'
        counter += 1
    return username


@api_view(['POST'])
@permission_classes([AllowAny])
def signup_view(request):
    serializer = SignupSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        access_token, refresh_token = _issue_tokens(user)
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Account created successfully',
            'token': access_token,
            'refresh': refresh_token,
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    email = serializer.validated_data['email'].strip().lower()
    password = serializer.validated_data['password']

    user = User.objects.filter(email__iexact=email).first()
    if user is None or not user.is_active or not user.check_password(password):
        # Generic 401 prevents account enumeration
        return Response({'error': 'Invalid email or password.'}, status=status.HTTP_401_UNAUTHORIZED)

    access_token, refresh_token = _issue_tokens(user)
    return Response({
        'user': UserSerializer(user).data,
        'message': 'Login successful',
        'token': access_token,
        'refresh': refresh_token,
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def firebase_session(request):
    """
    Verify a Firebase ID token and return the authoritative backend user profile & role.
    Never trusts client-supplied UID or privileged roles.
    """
    id_token = request.data.get('id_token') or _extract_bearer_token(request)
    if not id_token:
        return Response({'error': 'Firebase ID token is required.'}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        claims = verify_firebase_token(id_token)
    except ValueError as exc:
        return Response({'error': str(exc)}, status=status.HTTP_401_UNAUTHORIZED)

    firebase_uid = claims.get('uid')
    email = (claims.get('email') or '').strip().lower()
    phone_number = (claims.get('phone_number') or '').strip() or None
    if not firebase_uid:
        return Response({'error': 'Invalid Firebase token claims.'}, status=status.HTTP_401_UNAUTHORIZED)

    user = User.objects.filter(firebase_uid=firebase_uid).first()
    if user is None and email and claims.get('email_verified'):
        user = User.objects.filter(email__iexact=email).first()
        if user and not user.firebase_uid:
            user.firebase_uid = firebase_uid
            user.save(update_fields=['firebase_uid'])

    if user is None and phone_number:
        user = User.objects.filter(phone_number=phone_number).first()
        if user and not user.firebase_uid:
            user.firebase_uid = firebase_uid
            user.save(update_fields=['firebase_uid'])

    if user is None:
        # Create new non-privileged account strictly from verified Firebase claims
        requested_role = str(request.data.get('role') or 'tenant').strip().lower()
        safe_role = requested_role if requested_role in SELF_REGISTER_ROLES else 'tenant'
        display_name = str(request.data.get('name') or claims.get('name') or '').strip()
        city = str(request.data.get('city') or '').strip()
        phone = str(request.data.get('phone') or phone_number or '').strip()

        base_username = email.split('@')[0] if email else f"user_{(phone_number or firebase_uid)[-8:]}"
        username = _unique_username(base_username)
        safe_email = email or f"{username}@roomsetu.local"

        name_parts = display_name.split(' ', 1) if display_name else ['']
        user = User.objects.create_user(
            username=username,
            email=safe_email,
            password=secrets.token_urlsafe(32),
            first_name=name_parts[0],
            last_name=name_parts[1] if len(name_parts) > 1 else '',
            role=safe_role,
            city=city,
            phone=phone,
            phone_number=phone_number,
            firebase_uid=firebase_uid,
            is_phone_verified=bool(phone_number),
            is_staff=False,
            is_superuser=False,
        )
    elif not user.is_active:
        return Response({'error': 'Account is disabled.'}, status=status.HTTP_403_FORBIDDEN)

    access_token, refresh_token = _issue_tokens(user)
    return Response({
        'user': UserSerializer(user).data,
        'token': access_token,
        'refresh': refresh_token,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request)
    return Response({'message': 'Logout successful'})


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_account_view(request):
    """Permanently delete the currently authenticated user's backend account."""
    user = request.user
    user_id = user.pk
    firebase_uid = user.firebase_uid

    # Clear Django session first, then permanently delete the user record
    logout(request)
    user.delete()
    logger.info('Permanently deleted backend account id=%s firebase_uid=%s', user_id, bool(firebase_uid))

    return Response({'message': 'Account permanently deleted.'}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def current_user(request):
    return Response(UserSerializer(request.user).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def check_user_view(request):
    """Authenticated check only (prevents unauthenticated user enumeration)."""
    email = str(request.data.get('email') or '').strip().lower()
    if not email:
        return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)
    if not is_admin_user(request.user) and email != (request.user.email or '').lower():
        return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
    user = User.objects.filter(email__iexact=email).first()
    if user:
        return Response({'exists': True, 'user': UserSerializer(user).data})
    return Response({'exists': False})


@api_view(['POST'])
@permission_classes([AllowAny])
def verify_phone_login(request):
    """Verify Firebase ID token for phone authentication (never trusts body phone_number)."""
    id_token = request.data.get('id_token') or _extract_bearer_token(request)
    if not id_token:
        return Response({'error': 'ID token is required'}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        firebase_data = verify_firebase_token(id_token)
    except ValueError as e:
        return Response({'error': str(e)}, status=status.HTTP_401_UNAUTHORIZED)

    phone_number = (firebase_data.get('phone_number') or '').strip()
    firebase_uid = (firebase_data.get('uid') or '').strip()

    if not firebase_uid or not phone_number:
        return Response(
            {'error': 'Verified token does not contain phone authentication claims.'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    user = User.objects.filter(firebase_uid=firebase_uid).first() or User.objects.filter(phone_number=phone_number).first()
    if user:
        if not user.firebase_uid:
            user.firebase_uid = firebase_uid
            user.is_phone_verified = True
            user.save(update_fields=['firebase_uid', 'is_phone_verified'])
        if not user.is_active:
            return Response({'error': 'Account is disabled.'}, status=status.HTTP_403_FORBIDDEN)
        access_token, refresh_token = _issue_tokens(user)
        return Response({
            'exists': True,
            'user': UserSerializer(user).data,
            'token': access_token,
            'refresh': refresh_token,
            'needs_role_selection': False,
            'message': 'Login successful',
        })

    return Response({
        'exists': False,
        'phone_number': phone_number,
        'needs_role_selection': True,
        'message': 'Phone verified. Please select your role.',
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def save_role(request):
    """
    Create a new phone-authenticated user with a self-registration role.
    Strictly requires a valid Firebase ID token and extracts UID/phone ONLY from the token.
    Never allows setting admin/developer role or changing an existing user's role.
    """
    id_token = request.data.get('id_token') or _extract_bearer_token(request)
    if not id_token:
        return Response({'error': 'Verified Firebase ID token is required.'}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        firebase_data = verify_firebase_token(id_token)
    except ValueError as e:
        return Response({'error': str(e)}, status=status.HTTP_401_UNAUTHORIZED)

    firebase_uid = (firebase_data.get('uid') or '').strip()
    phone_number = (firebase_data.get('phone_number') or '').strip()
    if not firebase_uid or not phone_number:
        return Response({'error': 'Invalid Firebase phone token.'}, status=status.HTTP_401_UNAUTHORIZED)

    role = str(request.data.get('role') or '').strip().lower()
    if role not in SELF_REGISTER_ROLES:
        return Response(
            {'error': f'Invalid role. Allowed roles: {", ".join(SELF_REGISTER_ROLES)}'},
            status=status.HTTP_403_FORBIDDEN,
        )

    name = str(request.data.get('name') or '').strip()
    city = str(request.data.get('city') or '').strip()

    existing = User.objects.filter(firebase_uid=firebase_uid).first() or User.objects.filter(phone_number=phone_number).first()
    if existing:
        # Never allow role escalation on existing accounts via this endpoint
        access_token, refresh_token = _issue_tokens(existing)
        return Response({
            'user': UserSerializer(existing).data,
            'token': access_token,
            'refresh': refresh_token,
            'message': 'Account already registered.',
        })

    base_username = f"user_{phone_number.replace('+', '').replace(' ', '').replace('-', '')}"
    username = _unique_username(base_username)
    name_parts = name.split(' ', 1) if name else ['']

    user = User.objects.create_user(
        username=username,
        email=f"{username}@roomsetu.local",
        password=secrets.token_urlsafe(32),
        phone_number=phone_number,
        phone=phone_number,
        firebase_uid=firebase_uid,
        is_phone_verified=True,
        role=role,
        city=city,
        first_name=name_parts[0],
        last_name=name_parts[1] if len(name_parts) > 1 else '',
        is_staff=False,
        is_superuser=False,
    )

    access_token, refresh_token = _issue_tokens(user)
    return Response({
        'user': UserSerializer(user).data,
        'token': access_token,
        'refresh': refresh_token,
        'message': 'Account created successfully',
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def check_phone_exists(request):
    phone_number = str(request.data.get('phone_number') or '').strip()
    if not phone_number:
        return Response({'error': 'Phone number is required'}, status=status.HTTP_400_BAD_REQUEST)
    if not is_admin_user(request.user) and phone_number != (request.user.phone_number or ''):
        return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
    return Response({'exists': User.objects.filter(phone_number=phone_number).exists()})


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        if self.action in ('list', 'create', 'destroy'):
            return [IsAuthenticated(), IsAdminRole()]
        return [IsAuthenticated(), IsSelfOrAdmin()]

    def get_serializer_class(self):
        if self.action in ('update', 'partial_update') and not is_admin_user(self.request.user):
            return UserSelfUpdateSerializer
        return UserSerializer

    def get_queryset(self):
        if is_admin_user(self.request.user):
            return User.objects.all().order_by('-id')
        return User.objects.filter(pk=self.request.user.pk)
