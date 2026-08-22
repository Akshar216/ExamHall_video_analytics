import random
from django.shortcuts import render, redirect
from django.core.mail import send_mail
from django.core.cache import cache
from django.contrib import messages
from django.conf import settings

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


# -----------------------------------------------------------------------------
# CUSTOM OTP PASSWORD RESET FLOW (TEMPLATE-BASED UI)
# -----------------------------------------------------------------------------


    """Handles requesting the OTP and sending the email."""
def request_otp_view(request):
    """Handles requesting the OTP and sending the email."""
    if request.method == 'POST':
        # Add .strip() here to kill any accidental spaces!
        raw_email = request.POST.get('email', '')
        email = raw_email.strip()
        # Check if user exists in the database (case-insensitive)
        if User.objects.filter(email__iexact=email).exists():
            # 1. Generate a secure 6-digit OTP
            otp = str(random.randint(100000, 999999))
            
            # 2. Save to Django Cache (Expires automatically in 10 minutes)
            cache.set(f'otp_{email}', otp, timeout=600)
            
            # 3. Send professional email
            send_mail(
                subject='Your Security Code',
                message=f'Your 6-digit verification code is: {otp}\n\nThis code is valid for 10 minutes.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
        
            # 4. ONLY redirect if the email was successfully found and sent
            request.session['reset_email'] = email
            return redirect('verify_otp')
            
        else:
            # 5. NEW: If the email doesn't exist, stop them and show an error!
            from django.contrib import messages
            messages.error(request, "Invalid Email ID. No account found with this address.")
            
    return render(request, 'account/password_reset.html')


def verify_otp_view(request):
    """Handles verifying the 6-digit OTP."""
    email = request.session.get('reset_email')
    
    # If they somehow got here without requesting a code, boot them back
    if not email:
        return redirect('account_reset_password')

    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        cached_otp = cache.get(f'otp_{email}')

        if cached_otp and entered_otp == cached_otp:
            # Code matches! Mark as verified in session
            request.session['otp_verified'] = True
            return redirect('set_new_password')
        else:
            messages.error(request, "Invalid or expired code. Please try again.")

    return render(request, 'account/verify_otp.html', {'email': email})


def set_new_password_view(request):
    """Handles setting the new password after OTP verification."""
    email = request.session.get('reset_email')
    
    # Check if they actually passed the OTP phase
    if not request.session.get('otp_verified') or not email:
        return redirect('account_reset_password')

    if request.method == 'POST':
        password = request.POST.get('password')
        confirm = request.POST.get('password_confirm')

        if password == confirm:
            # Update the user's password
            user = User.objects.get(email=email)
            user.set_password(password)
            user.save()
            
            # Clean up cache and session data for security
            del request.session['reset_email']
            del request.session['otp_verified']
            cache.delete(f'otp_{email}')
            
            messages.success(request, "Password successfully reset! You can now log in.")
            return redirect('login')
        else:
            messages.error(request, "Passwords do not match.")

    return render(request, 'account/password_reset_from_key.html')