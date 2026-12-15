from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import BookingRateThrottle, IsAdminRole
from apps.bookings.serializers import BookingSerializer
from apps.bookings.services import BookingConflictError
from .models import Payment, Refund
from .serializers import (
    PaymentSerializer,
    RefundSerializer,
    SimulatedCheckoutSerializer,
)
from .services import PaymentError, SimulatedPaymentService


class SimulatedCheckoutView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [BookingRateThrottle]

    def post(self, request):
        serializer = SimulatedCheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        meta = {
            "upi_id": data.get("upi_id", ""),
            "card_last4": data.get("card_last4", ""),
            "wallet_name": data.get("wallet_name", ""),
        }
        try:
            result = SimulatedPaymentService.process_payment(
                user=request.user,
                booking_id=data["booking_id"],
                method=data["method"],
                idempotency_key=data["idempotency_key"],
                simulate_outcome=data["simulate_outcome"],
                meta=meta,
            )
        except BookingConflictError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except PaymentError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        payment = result["payment"]
        booking = result["booking"]
        http_status = (
            status.HTTP_200_OK
            if payment.status == Payment.SUCCESS
            else status.HTTP_402_PAYMENT_REQUIRED
        )
        return Response(
            {
                "payment": PaymentSerializer(payment).data,
                "booking": BookingSerializer(booking).data,
                "idempotent_replay": result["idempotent_replay"],
            },
            status=http_status,
        )


class CustomerPaymentListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PaymentSerializer

    def get_queryset(self):
        return (
            Payment.objects.select_related("booking", "user")
            .prefetch_related("transactions")
            .filter(user=self.request.user)
        )


class CustomerRefundListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RefundSerializer

    def get_queryset(self):
        return Refund.objects.select_related("payment", "booking", "booking__user").filter(
            booking__user=self.request.user
        )


class AdminPaymentListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = PaymentSerializer
    filterset_fields = ["status", "method"]
    search_fields = ["gateway_ref", "booking__booking_code", "user__email"]

    def get_queryset(self):
        return Payment.objects.select_related("booking", "user").prefetch_related("transactions").all()


class AdminRefundListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = RefundSerializer
    filterset_fields = ["status"]

    def get_queryset(self):
        return Refund.objects.select_related("payment", "booking", "booking__user").all()


class AdminRefundActionView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        action = request.data.get("action", "APPROVE").upper()
        note = request.data.get("note", "")
        try:
            refund = SimulatedPaymentService.process_refund_action(
                refund_id=pk, admin_user=request.user, action=action, note=note
            )
        except Refund.DoesNotExist:
            return Response({"detail": "Refund not found."}, status=status.HTTP_404_NOT_FOUND)
        except PaymentError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=request.user,
            action=f"REFUND_{action}",
            entity_type="Refund",
            entity_id=str(refund.id),
            after_state={"status": refund.status, "amount": str(refund.amount)},
            request=request,
        )
        return Response(RefundSerializer(refund).data)
