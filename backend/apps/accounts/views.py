from django.db.models import Count
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Role, User
from .permissions import AuthRateThrottle, IsAdminRole
from .serializers import (
    AdminCustomerSerializer,
    ChangePasswordSerializer,
    CineflixTokenObtainPairSerializer,
    MeUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = CineflixTokenObtainPairSerializer.get_token(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]
    serializer_class = CineflixTokenObtainPairSerializer


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        return Response({"detail": "Logged out successfully."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = MeUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.update(request.user, serializer.validated_data)
        return Response(UserSerializer(user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password", "updated_at"])
        return Response({"detail": "Password updated successfully."})


class AdminCustomerListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AdminCustomerSerializer
    search_fields = ["email", "full_name", "profile__phone"]
    filterset_fields = ["is_active"]

    def get_queryset(self):
        return (
            User.objects.select_related("role", "profile", "profile__preferred_city")
            .filter(role__name=Role.CUSTOMER)
            .annotate(bookings_count=Count("bookings"))
            .order_by("-date_joined")
        )


class AdminCustomerDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AdminCustomerSerializer
    lookup_field = "id"

    def get_queryset(self):
        return (
            User.objects.select_related("role", "profile", "profile__preferred_city")
            .filter(role__name=Role.CUSTOMER)
            .annotate(bookings_count=Count("bookings"))
        )

    def perform_update(self, serializer):
        before = {"is_active": serializer.instance.is_active}
        instance = serializer.save()
        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=self.request.user,
            action="CUSTOMER_UPDATED",
            entity_type="User",
            entity_id=str(instance.id),
            before_state=before,
            after_state={"is_active": instance.is_active},
            request=self.request,
        )
