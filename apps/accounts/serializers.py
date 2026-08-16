from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User, UserRole


class UserSerializer(serializers.ModelSerializer):
    """Serializer for displaying user profile details."""
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'role',
            'role_display',
            'phone_number',
            'badge_number',
            'department',
            'is_active',
            'created_at',
            'updated_at',
            'last_login',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_login']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for registering new platform users."""
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'password',
            'password_confirm',
            'role',
            'phone_number',
            'badge_number',
            'department',
        ]

    def validate(self, attrs):
        if attrs.get('password') != attrs.get('password_confirm'):
            raise serializers.ValidationError({"password": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(
            password=password,
            **validated_data
        )
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom JWT token serializer providing rich user claims and response payload."""
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Custom claims
        token['email'] = user.email
        token['username'] = user.username
        token['role'] = user.role
        token['full_name'] = f"{user.first_name} {user.last_name}".strip() or user.username
        token['badge_number'] = user.badge_number or ''
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        # Include user profile object in response data
        data['user'] = UserSerializer(self.user).data
        return data


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating current user profile."""
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone_number', 'department', 'badge_number']


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for changing passwords securely."""
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True)
    new_password_confirm = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        if attrs.get('new_password') != attrs.get('new_password_confirm'):
            raise serializers.ValidationError({'new_password': 'New passwords do not match.'})
        return attrs
