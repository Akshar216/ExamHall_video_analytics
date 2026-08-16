from rest_framework import generics, permissions, status, viewsets, serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from drf_spectacular.utils import extend_schema, extend_schema_view

from .models import User
from .permissions import IsAdmin
from .serializers import (
    UserSerializer,
    UserRegistrationSerializer,
    CustomTokenObtainPairSerializer,
    UserProfileUpdateSerializer,
    ChangePasswordSerializer,
)


@extend_schema_view(
    post=extend_schema(
        summary="User Authentication Login",
        description="Authenticate with email and password to receive JWT access and refresh tokens.",
    )
)
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


@extend_schema(
    summary="Register a new platform user",
    description="Allows creating new user accounts. Public or admin registration.",
)
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                '_message': 'User registered successfully.',
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    summary="Get or update current authenticated user profile",
    description="Retrieve the authenticated user's profile details or update their contact info.",
)
class CurrentUserView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserProfileUpdateSerializer
        return UserSerializer


@extend_schema(
    summary="Change password",
    description="Change the current user's password securely by verifying the old password.",
    request=ChangePasswordSerializer,
    responses={200: serializers.Serializer},
)
class ChangePasswordView(APIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response(
                {'old_password': ['Current password is incorrect.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data['new_password'])
        user.save()

        return Response({'_message': 'Password changed successfully.'}, status=status.HTTP_200_OK)


@extend_schema_view(
    list=extend_schema(summary="List all users (Admin only)"),
    retrieve=extend_schema(summary="Get user details by ID (Admin only)"),
    create=extend_schema(summary="Create a new user (Admin only)"),
    update=extend_schema(summary="Update a user (Admin only)"),
    partial_update=extend_schema(summary="Partial update a user (Admin only)"),
    destroy=extend_schema(summary="Delete a user (Admin only)"),
)
class UserManagementViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]
    filterset_fields = ['role', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'badge_number']
    ordering_fields = ['created_at', 'last_login', 'username']
