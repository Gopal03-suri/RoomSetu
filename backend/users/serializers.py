from rest_framework import serializers
from .models import User

SELF_REGISTER_ROLES = ('tenant', 'owner', 'agent')


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'avatar', 'city', 'phone', 'phone_number']
        read_only_fields = ['id', 'role', 'email', 'username', 'phone_number']


class UserSelfUpdateSerializer(serializers.ModelSerializer):
    """Restricts self-updates to non-privileged profile fields only."""
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'avatar', 'city', 'phone']


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    role = serializers.ChoiceField(choices=SELF_REGISTER_ROLES, default='tenant')

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'first_name', 'last_name', 'role', 'city', 'phone']

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return normalized

    def validate_role(self, value):
        normalized = str(value or 'tenant').strip().lower()
        if normalized not in SELF_REGISTER_ROLES:
            raise serializers.ValidationError('Invalid role for self-registration.')
        return normalized

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            role=validated_data.get('role', 'tenant'),
            city=validated_data.get('city', ''),
            phone=validated_data.get('phone', ''),
            is_staff=False,
            is_superuser=False,
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
