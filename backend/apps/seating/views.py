from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import BookingRateThrottle, IsAdminRole
from apps.theatres.models import Screen
from .models import SeatCategory, SeatHold
from .serializers import (
    CreateSeatHoldSerializer,
    SeatCategorySerializer,
    SeatHoldSerializer,
)
from .services import (
    HoldNotFoundError,
    SeatConflictError,
    SeatReservationEngine,
    SeatReservationError,
    generate_screen_layout,
)


class SeatCategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = SeatCategorySerializer
    queryset = SeatCategory.objects.all()
    pagination_class = None


class AdminSeatCategoryDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = SeatCategorySerializer
    queryset = SeatCategory.objects.all()


class CreateSeatHoldView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [BookingRateThrottle]

    def post(self, request):
        serializer = CreateSeatHoldSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            hold = SeatReservationEngine.create_hold(
                user=request.user,
                show_id=serializer.validated_data["show_id"],
                show_seat_ids=serializer.validated_data["show_seat_ids"],
            )
        except SeatConflictError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except SeatReservationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(SeatHoldSerializer(hold).data, status=status.HTTP_201_CREATED)


class SeatHoldDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, hold_token):
        SeatReservationEngine.release_expired_holds()
        hold = get_object_or_404(SeatHold, hold_token=hold_token)
        if hold.user_id != request.user.id and not request.user.is_admin_role:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        return Response(SeatHoldSerializer(hold).data)

    def delete(self, request, hold_token):
        try:
            released = SeatReservationEngine.release_hold(request.user, hold_token)
        except HoldNotFoundError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except SeatReservationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        return Response({"released": released})


class AdminRegenerateScreenSeatsView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, screen_id):
        screen = get_object_or_404(Screen, id=screen_id)
        if "total_rows" in request.data:
            screen.total_rows = int(request.data["total_rows"])
        if "total_cols" in request.data:
            screen.total_cols = int(request.data["total_cols"])
        screen.save()
        seats = generate_screen_layout(screen, recreate=True)
        return Response(
            {
                "screen_id": screen.id,
                "seat_capacity": screen.seat_capacity,
                "total_nodes": len(seats),
            }
        )
