from django.conf import settings
from django.db import models


class Payment(models.Model):
    UPI = "UPI"
    CARD = "CARD"
    WALLET = "WALLET"
    METHOD_CHOICES = [
        (UPI, "UPI"),
        (CARD, "Credit / Debit Card"),
        (WALLET, "Digital Wallet"),
    ]

    INITIATED = "INITIATED"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"
    STATUS_CHOICES = [
        (INITIATED, "Initiated"),
        (SUCCESS, "Success"),
        (FAILED, "Failed"),
        (REFUNDED, "Refunded"),
    ]

    booking = models.ForeignKey(
        "bookings.Booking", on_delete=models.PROTECT, related_name="payments"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payments"
    )
    idempotency_key = models.CharField(max_length=128, unique=True, db_index=True)
    method = models.CharField(max_length=16, choices=METHOD_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=INITIATED, db_index=True
    )
    gateway_ref = models.CharField(max_length=64, unique=True)
    masked_instrument = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "payments"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment<{self.gateway_ref}> {self.status} ₹{self.amount}"


class PaymentTransaction(models.Model):
    CHARGE = "CHARGE"
    REFUND = "REFUND"
    TX_TYPE_CHOICES = [
        (CHARGE, "Charge"),
        (REFUND, "Refund"),
    ]

    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    STATUS_CHOICES = [
        (SUCCESS, "Success"),
        (FAILED, "Failed"),
    ]

    payment = models.ForeignKey(
        Payment, on_delete=models.CASCADE, related_name="transactions"
    )
    transaction_type = models.CharField(max_length=16, choices=TX_TYPE_CHOICES)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)
    request_payload = models.JSONField(default=dict, blank=True)
    response_payload = models.JSONField(default=dict, blank=True)
    failure_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payment_transactions"
        ordering = ["-created_at"]


class Refund(models.Model):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    PROCESSED = "PROCESSED"
    REJECTED = "REJECTED"
    STATUS_CHOICES = [
        (PENDING, "Pending Review"),
        (APPROVED, "Approved"),
        (PROCESSED, "Processed"),
        (REJECTED, "Rejected"),
    ]

    payment = models.ForeignKey(
        Payment, on_delete=models.PROTECT, related_name="refunds"
    )
    booking = models.ForeignKey(
        "bookings.Booking", on_delete=models.PROTECT, related_name="refunds"
    )
    refund_ref = models.CharField(max_length=64, unique=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.CharField(max_length=255, blank=True)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=PENDING, db_index=True
    )
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_refunds",
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "refunds"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Refund<{self.refund_ref}> {self.status} ₹{self.amount}"
