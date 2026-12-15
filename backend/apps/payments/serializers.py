from rest_framework import serializers

from .models import Payment, PaymentTransaction, Refund


class PaymentTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentTransaction
        fields = [
            "id",
            "transaction_type",
            "status",
            "request_payload",
            "response_payload",
            "failure_reason",
            "created_at",
        ]


class PaymentSerializer(serializers.ModelSerializer):
    booking_code = serializers.CharField(source="booking.booking_code", read_only=True)
    customer_email = serializers.EmailField(source="user.email", read_only=True)
    transactions = PaymentTransactionSerializer(many=True, read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "booking",
            "booking_code",
            "customer_email",
            "idempotency_key",
            "method",
            "amount",
            "status",
            "gateway_ref",
            "masked_instrument",
            "transactions",
            "created_at",
        ]


class SimulatedCheckoutSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField()
    method = serializers.ChoiceField(choices=Payment.METHOD_CHOICES)
    idempotency_key = serializers.CharField(max_length=128)
    simulate_outcome = serializers.ChoiceField(
        choices=[
            ("SUCCESS", "Success"),
            ("INSUFFICIENT_FUNDS", "Insufficient Funds"),
            ("GATEWAY_TIMEOUT", "Gateway Timeout"),
            ("BANK_DECLINED", "Bank Declined"),
        ],
        default="SUCCESS",
    )
    upi_id = serializers.CharField(required=False, allow_blank=True, max_length=64)
    card_last4 = serializers.CharField(required=False, allow_blank=True, max_length=4)
    wallet_name = serializers.CharField(required=False, allow_blank=True, max_length=40)


class RefundSerializer(serializers.ModelSerializer):
    booking_code = serializers.CharField(source="booking.booking_code", read_only=True)
    gateway_ref = serializers.CharField(source="payment.gateway_ref", read_only=True)
    customer_email = serializers.EmailField(source="booking.user.email", read_only=True)

    class Meta:
        model = Refund
        fields = [
            "id",
            "payment",
            "gateway_ref",
            "booking",
            "booking_code",
            "customer_email",
            "refund_ref",
            "amount",
            "reason",
            "status",
            "processed_by",
            "processed_at",
            "created_at",
        ]
