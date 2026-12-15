import base64

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import BookingRateThrottle, IsAdminRole
from apps.food.services import FoodStockError
from .models import Booking
from .pdf_service import generate_booking_pdf, generate_qr_png_bytes
from .serializers import (
    BookingSerializer,
    CreateBookingInputSerializer,
    VerifyQRSerializer,
)
from .services import BookingConflictError, BookingError, BookingService


class CustomerBookingListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [BookingRateThrottle]

    def get(self, request):
        bookings = (
            Booking.objects.select_related(
                "user",
                "show",
                "show__movie",
                "show__screen",
                "show__screen__theatre",
                "show__screen__theatre__city",
            )
            .prefetch_related("booking_seats__seat__category", "food_orders__items__food_item")
            .filter(user=request.user)
            .order_by("-created_at")
        )
        return Response(BookingSerializer(bookings, many=True).data)

    def post(self, request):
        serializer = CreateBookingInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            booking = BookingService.create_pending_booking(
                user=request.user,
                hold_token=str(serializer.validated_data["hold_token"]),
                idempotency_key=serializer.validated_data["idempotency_key"],
                food_items=serializer.validated_data.get("food_items"),
            )
        except BookingConflictError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except (BookingError, FoodStockError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class CustomerBookingDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        booking = get_object_or_404(
            Booking.objects.select_related(
                "user",
                "show",
                "show__movie",
                "show__screen",
                "show__screen__theatre",
                "show__screen__theatre__city",
            ).prefetch_related(
                "booking_seats__seat__category", "food_orders__items__food_item"
            ),
            id=pk,
        )
        if booking.user_id != request.user.id and not request.user.is_admin_role:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        return Response(BookingSerializer(booking).data)


class BookingPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        booking = get_object_or_404(
            Booking.objects.select_related(
                "user",
                "show",
                "show__movie",
                "show__screen",
                "show__screen__theatre",
                "show__screen__theatre__city",
            ).prefetch_related("booking_seats__seat__category", "food_orders__items__food_item"),
            id=pk,
        )
        if booking.user_id != request.user.id and not request.user.is_admin_role:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        pdf_bytes = generate_booking_pdf(booking)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="CINEFLIX-{booking.booking_code}.pdf"'
        )
        return response


class BookingQRView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        booking = get_object_or_404(Booking, id=pk)
        if booking.user_id != request.user.id and not request.user.is_admin_role:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        payload = booking.qr_payload or f'{{"booking_code":"{booking.booking_code}"}}'
        png_bytes = generate_qr_png_bytes(payload)
        b64 = base64.b64encode(png_bytes).decode("ascii")
        return Response(
            {
                "booking_code": booking.booking_code,
                "qr_payload": booking.qr_payload,
                "qr_signature": booking.qr_signature,
                "qr_image_data_url": f"data:image/png;base64,{b64}",
            }
        )


class CancelBookingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        reason = request.data.get("reason", "")
        try:
            booking = BookingService.cancel_booking(request.user, pk, reason=reason)
        except Booking.DoesNotExist:
            return Response({"detail": "Booking not found."}, status=status.HTTP_404_NOT_FOUND)
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(BookingSerializer(booking).data)


class AdminVerifyQRView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request):
        serializer = VerifyQRSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = BookingService.verify_qr_ticket(
                qr_payload=serializer.validated_data["qr_payload"],
                qr_signature=serializer.validated_data["qr_signature"],
                mark_checked_in=serializer.validated_data["mark_checked_in"],
            )
        except BookingError as exc:
            return Response({"valid": False, "detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)


class AdminBookingListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = BookingSerializer
    filterset_fields = ["status", "show", "show__movie", "show__screen__theatre"]
    search_fields = ["booking_code", "user__email", "user__full_name", "show__movie__title"]

    def get_queryset(self):
        return (
            Booking.objects.select_related(
                "user",
                "show",
                "show__movie",
                "show__screen",
                "show__screen__theatre",
                "show__screen__theatre__city",
            )
            .prefetch_related("booking_seats__seat__category", "food_orders__items__food_item")
            .all()
        )
