import secrets
from typing import Any, Dict

from django.db import transaction
from django.utils import timezone

from apps.bookings.models import Booking
from apps.bookings.services import BookingConflictError, BookingError, BookingService
from .models import Payment, PaymentTransaction, Refund


class PaymentError(Exception):
    """Base error for simulated payment processing."""


FAILURE_REASONS = {
    "INSUFFICIENT_FUNDS": "Simulated bank decline: Insufficient balance in account.",
    "GATEWAY_TIMEOUT": "Simulated gateway timeout: Upstream acquirer did not respond in time.",
    "BANK_DECLINED": "Simulated issuer decline: Transaction declined by issuing bank.",
}


class SimulatedPaymentService:
    """
    Safe, idempotent Simulated Payment Gateway (UPI, Card, Wallet).
    Never collects or persists real payment credentials.
    """

    @staticmethod
    def _mask_instrument(method: str, meta: Dict[str, Any]) -> str:
        meta = meta or {}
        if method == Payment.UPI:
            vpa = str(meta.get("upi_id") or "demo@cineflixupi")
            return vpa[:3] + "***@" + vpa.split("@")[-1] if "@" in vpa else "demo***@upi"
        if method == Payment.CARD:
            last4 = str(meta.get("card_last4") or "4242")[-4:]
            return f"SIM-CARD •••• {last4}"
        wallet_name = str(meta.get("wallet_name") or "CinePay Wallet")
        return f"{wallet_name} (Simulated)"

    @classmethod
    def process_payment(
        cls,
        user,
        booking_id: int,
        method: str,
        idempotency_key: str,
        simulate_outcome: str = "SUCCESS",
        meta: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        if not idempotency_key:
            raise PaymentError("idempotency_key is required.")

        existing = (
            Payment.objects.select_related("booking")
            .filter(idempotency_key=idempotency_key)
            .first()
        )
        if existing:
            if existing.user_id != user.id:
                raise PaymentError("Idempotency key belongs to another user.")
            return {"payment": existing, "booking": existing.booking, "idempotent_replay": True}

        with transaction.atomic():
            booking = Booking.objects.select_for_update().filter(id=booking_id).first()
            if not booking:
                raise PaymentError("Booking not found.")
            if booking.user_id != user.id:
                raise PaymentError("You do not own this booking.")
            if booking.status == Booking.CONFIRMED:
                raise PaymentError("Booking is already confirmed and paid.")
            if booking.status != Booking.PENDING:
                raise PaymentError(f"Booking cannot be paid in status {booking.status}.")

            if booking.hold and booking.hold.expires_at < timezone.now():
                raise BookingConflictError(
                    "Your 5-minute seat hold has expired. Please re-select seats."
                )

            masked = cls._mask_instrument(method, meta)
            gateway_ref = f"SIMPAY-{secrets.token_hex(5).upper()}"
            is_success = simulate_outcome == "SUCCESS"

            payment = Payment.objects.create(
                booking=booking,
                user=user,
                idempotency_key=idempotency_key,
                method=method,
                amount=booking.total_amount,
                status=Payment.SUCCESS if is_success else Payment.FAILED,
                gateway_ref=gateway_ref,
                masked_instrument=masked,
            )

            failure_reason = "" if is_success else FAILURE_REASONS.get(
                simulate_outcome, "Simulated payment declined."
            )

            PaymentTransaction.objects.create(
                payment=payment,
                transaction_type=PaymentTransaction.CHARGE,
                status=PaymentTransaction.SUCCESS if is_success else PaymentTransaction.FAILED,
                request_payload={"method": method, "masked_instrument": masked, "mode": simulate_outcome},
                response_payload={
                    "gateway_ref": gateway_ref,
                    "amount": str(booking.total_amount),
                    "simulated": True,
                },
                failure_reason=failure_reason,
            )

            if is_success:
                booking = BookingService.confirm_booking(booking)
            else:
                from apps.notifications.services import NotificationService

                NotificationService.notify_payment_failed(booking, failure_reason)

            return {"payment": payment, "booking": booking, "idempotent_replay": False}

    @classmethod
    def process_refund_action(
        cls, refund_id: int, admin_user, action: str, note: str = ""
    ) -> Refund:
        now = timezone.now()
        with transaction.atomic():
            refund = (
                Refund.objects.select_for_update()
                .select_related("payment", "booking")
                .get(id=refund_id)
            )
            if refund.status == Refund.PROCESSED:
                return refund

            if action == "APPROVE":
                refund.status = Refund.PROCESSED
                refund.processed_by = admin_user
                refund.processed_at = now
                if note:
                    refund.reason = note[:255]
                refund.save(update_fields=["status", "processed_by", "processed_at", "reason"])

                refund.payment.status = Payment.REFUNDED
                refund.payment.save(update_fields=["status"])

                PaymentTransaction.objects.create(
                    payment=refund.payment,
                    transaction_type=PaymentTransaction.REFUND,
                    status=PaymentTransaction.SUCCESS,
                    request_payload={"refund_ref": refund.refund_ref, "admin": admin_user.email},
                    response_payload={"amount": str(refund.amount), "status": "PROCESSED"},
                )
            elif action == "REJECT":
                refund.status = Refund.REJECTED
                refund.processed_by = admin_user
                refund.processed_at = now
                if note:
                    refund.reason = note[:255]
                refund.save(update_fields=["status", "processed_by", "processed_at", "reason"])
            else:
                raise PaymentError("Action must be APPROVE or REJECT.")

            return refund
