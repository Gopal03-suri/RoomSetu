from rest_framework import serializers
from .models import OTP
from users.models import User
from django.utils import timezone
import random

class OTPSerializer(serializers.ModelSerializer):
    class Meta:
        model = OTP
        fields = ('phone_number', 'code')
        read_only_fields = ('code',)

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'phone_number')
        extra_kwargs = {'email': {'required': True}}

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            phone_number=validated_data['phone_number'],
            is_phone_verified=False,
        )
        return user

class OTPVerifySerializer(serializers.Serializer):
    phone_number = serializers.CharField()
    code = serializers.CharField(max_length=6)

    def validate(self, data):
        try:
            otp = OTP.objects.get(
                phone_number=data['phone_number'],
                code=data['code'],
                is_used=False,
            )
        except OTP.DoesNotExist:
            raise serializers.ValidationError('Invalid OTP')
        if otp.expires_at < timezone.now():
            raise serializers.ValidationError('OTP has expired')
        return data
