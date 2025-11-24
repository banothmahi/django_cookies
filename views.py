from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from django.core.mail import send_mail
import random

from .serializers import RegisterSerializer, VerifyRegisterSerializer, LoginSerializer, UserSerializer
from .models import RegistrationOTP, UserAuthToken

def generate_otp():
    return f"{random.randint(100000, 999999)}"

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        if User.objects.filter(email__iexact=email).exists():
            return Response({"detail": "User with that email already exists."}, status=status.HTTP_400_BAD_REQUEST)

        otp = generate_otp()
        RegistrationOTP.objects.create(email=email, otp=otp)

        send_mail(
            subject="Your registration OTP",
            message=f"Your OTP is: {otp}",
            from_email=None,
            recipient_list=[email],
        )
        return Response({"detail": "OTP sent to email. Use /api/register/verify to complete registration."}, status=status.HTTP_200_OK)

class VerifyRegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = VerifyRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        otp = serializer.validated_data['otp']

        try:
            entry = RegistrationOTP.objects.filter(email__iexact=email, otp=otp, verified=False).latest('created_at')
        except RegistrationOTP.DoesNotExist:
            return Response({"detail": "Invalid OTP."}, status=status.HTTP_400_BAD_REQUEST)

        if entry.is_expired():
            return Response({"detail": "OTP expired."}, status=status.HTTP_400_BAD_REQUEST)

        entry.verified = True
        entry.save()

        password = request.data.get('password')
        if not password:
            return Response({"detail": "Please include password field in this verify request."}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(email__iexact=email).exists():
            return Response({"detail": "User with that email already exists."}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(username=email, email=email, password=password)
        return Response({"detail": "Registration complete. You can now login."}, status=status.HTTP_201_CREATED)

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response({"detail": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        import uuid
        token_str = uuid.uuid4().hex
        expires_at = timezone.now() + timedelta(days=getattr(settings, "AUTH_TOKEN_EXPIRES_DAYS", 7))
        token = UserAuthToken.objects.create(user=user, token=token_str, expires_at=expires_at)

        response = Response({"detail": "Logged in"}, status=status.HTTP_200_OK)
        response.set_cookie(
            settings.AUTH_COOKIE_NAME,
            token.token,
            httponly=True,
            secure=False,
            samesite='Lax',
            expires=expires_at
        )
        return response

class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        token = request.COOKIES.get(settings.AUTH_COOKIE_NAME)
        if token:
            UserAuthToken.objects.filter(token=token).delete()

        response = Response({"detail": "Logged out"}, status=status.HTTP_200_OK)
        response.delete_cookie(settings.AUTH_COOKIE_NAME)
        return response
