from rest_framework import generics, status, permissions
from rest_framework.response import Response
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import OTP
from .serializers import UserRegistrationSerializer, OTPVerifySerializer, OTPSerializer
import random

User = get_user_model()

class RegisterView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = UserRegistrationSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        # generate OTP
        code = f"{random.randint(0, 999999):06d}"
        OTP.objects.update_or_create(
            phone_number=user.phone_number,
            defaults={
                'code': code,
                'created_at': timezone.now(),
                'expires_at': timezone.now() + timezone.timedelta(minutes=5),
                'is_used': False,
            },
        )
        # Mock send – replace with real SMS provider
        print(f"[MOCK SMS] OTP for {user.phone_number}: {code}")
        return Response({'detail': 'OTP sent to phone number.'}, status=status.HTTP_201_CREATED)

class VerifyOTPView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = OTPVerifySerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone_number']
        otp = OTP.objects.get(phone_number=phone, code=serializer.validated_data['code'], is_used=False)
        # Mark OTP used
        otp.is_used = True
        otp.save(update_fields=['is_used'])
        # Verify user
        user = User.objects.get(phone_number=phone)
        user.is_phone_verified = True
        user.save(update_fields=['is_phone_verified'])
        return Response({'detail': 'Phone verified successfully.'}, status=status.HTTP_200_OK)

class ResendOTPView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = OTPSerializer

    def post(self, request, *args, **kwargs):
        phone_number = request.data.get('phone_number')
        if not phone_number:
            return Response({'error': 'Phone number required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.get(phone_number=phone_number)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        # generate new OTP
        code = f"{random.randint(0, 999999):06d}"
        OTP.objects.update_or_create(
            phone_number=phone_number,
            defaults={
                'code': code,
                'created_at': timezone.now(),
                'expires_at': timezone.now() + timezone.timedelta(minutes=5),
                'is_used': False,
            },
        )
        print(f"[MOCK SMS] Resent OTP for {phone_number}: {code}")
        return Response({'detail': 'OTP resent.'}, status=status.HTTP_200_OK)
