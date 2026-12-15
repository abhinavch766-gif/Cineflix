import hashlib
import hmac
import json
import secrets
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.food.models import FoodOrder
from apps.food.services import FoodInventoryService
from apps.seating.models import SeatHold
from apps.shows.models import ShowSeat
from .models import Booking, BookingSeat


class BookingError(Exception):
    """Base error for booking operations."""


class BookingConflictError(BookingError):
    """Raised on seat or hold state conflicts."""


def _round2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class BookingService:
    """Transactional, idempotent Booking Engine with HMAC-SHA256 QR verification."""

    @staticmethod
    def generate_booking_code() -> str:
        date_part = timezone.localdate().strftime("%Y%m%d")
        rand_part = secrets.token_hex(3).upper()
        return f"CNFX-{date_part}-{rand_part}"

    @staticmethod
    def sign_qr_payload(payload_str: str) -> str:
        secret = settings.QR_SIGNING_SECRET.encode("utf-8")
        return hmac.new(secret, payload_str.encode("utf-8"), hashlib.sha256).hexdigest()

    @classmethod
    def verify_qr_ticket(
        cls, qr_payload: str, qr_signature: str, mark_checked_in: bool = False
    ) -> Dict[str, Any]:
        expected_sig = cls.sign_qr_payload(qr_payload)
        if not hmac.compare_digest(expected_sig, qr_signature or ""):
            raise BookingError("Invalid QR signature: ticket authenticity check failed.")

        try:
            data = json.loads(qr_payload)
        except json.JSONDecodeError as exc:
            raise BookingError("Malformed QR payload.") from exc

        booking_code = data.get("booking_code")
        booking = (
            Booking.objects.select_related(
                "user", "show", "show__movie", "show__screen", "show__screen__theatre"
            )
            .prefetch_related("booking_seats__seat")
            .filter(booking_code=booking_code)
            .first()
        )
        if not booking:
            raise BookingError("Booking record not found.")
        if booking.status != Booking.CONFIRMED:
            raise BookingError(f"Ticket is not valid for entry (status: {booking.status}).")

        already_checked_in = booking.checked_in_at is not None
        if mark_checked_in and not already_checked_in:
            booking.checked_in_at = timezone.now()
            booking.save(update_fields=["checked_in_at", "updated_at"])

        return {
            "valid": True,
            "already_checked_in": already_checked_in,
            "checked_in_at": booking.checked_in_at,
            "booking_code": booking.booking_code,
            "customer_name": booking.user.full_name,
            "movie_title": booking.show.movie.title,
            "theatre_name": booking.show.screen.theatre.name,
            "screen_name": booking.show.screen.name,
            "start_time": booking.show.start_time,
            "seats": [
                f"{bs.seat.row_label}{bs.seat.seat_number}"
                for bs in booking.booking_seats.filter(status=BookingSeat.ACTIVE)
            ],
        }

    @classmethod
    def create_pending_booking(
        cls,
        user,
        hold_token: str,
        idempotency_key: str,
        food_items: List[Dict[str, Any]] = None,
    ) -> Booking:
        if not idempotency_key:
            raise BookingError("idempotency_key is required.")

        existing = (
            Booking.objects.select_related("show", "show__movie", "show__screen__theatre")
            .filter(idempotency_key=idempotency_key)
            .first()
        )
        if existing:
            if existing.user_id != user.id:
                raise BookingError("Idempotency key belongs to a different user.")
            return existing

        now = timezone.now()
        with transaction.atomic():
            hold = (
                SeatHold.objects.select_for_update()
                .select_related("show", "show__screen")
                .filter(hold_token=hold_token)
                .first()
            )
            if not hold:
                raise BookingError("Seat hold not found.")
            if hold.user_id != user.id:
                raise BookingError("You do not own this seat hold.")
            if hold.status != SeatHold.ACTIVE or hold.expires_at < now:
                raise BookingConflictError("Seat hold has expired. Please select seats again.")

            # If a pending booking already exists for this active hold, return it cleanly
            existing_for_hold = Booking.objects.filter(
                hold=hold, user=user, status=Booking.PENDING
            ).first()
            if existing_for_hold and not food_items:
                return existing_for_hold

            seat_ids = sorted(set(int(sid) for sid in hold.seat_ids))
            show_seats = list(
                ShowSeat.objects.select_for_update()
                .select_related("seat")
                .filter(show=hold.show, id__in=seat_ids)
                .order_by("id")
            )
            if len(show_seats) != len(seat_ids):
                raise BookingError("Held seats mismatch show inventory.")

            for ss in show_seats:
                if ss.status != ShowSeat.HELD or ss.locked_by_id != user.id:
                    raise BookingConflictError(
                        f"Seat {ss.seat.row_label}{ss.seat.seat_number} is no longer held by you."
                    )

            ticket_subtotal = sum(
                (Decimal(str(ss.final_price)) for ss in show_seats), Decimal("0.00")
            )
            convenience_fee = _round2(
                ticket_subtotal * Decimal(str(settings.CONVENIENCE_FEE_RATE))
            )
            tax_amount = _round2(convenience_fee * Decimal(str(settings.TAX_RATE)))

            booking = Booking.objects.create(
                booking_code=cls.generate_booking_code(),
                user=user,
                show=hold.show,
                hold=hold,
                idempotency_key=idempotency_key,
                ticket_subtotal=_round2(ticket_subtotal),
                food_subtotal=Decimal("0.00"),
                convenience_fee=convenience_fee,
                tax_amount=tax_amount,
                discount_amount=Decimal("0.00"),
                total_amount=_round2(ticket_subtotal + convenience_fee + tax_amount),
                status=Booking.PENDING,
            )

            for ss in show_seats:
                BookingSeat.objects.create(
                    booking=booking,
                    show_seat=ss,
                    show=hold.show,
                    seat=ss.seat,
                    unit_price=ss.final_price,
                    status=BookingSeat.ACTIVE,
                    active_lock_token=f"{hold.show_id}:{ss.seat_id}",
                )

            if food_items:
                food_order = FoodInventoryService.create_food_order(
                    user=user,
                    theatre_id=hold.show.screen.theatre_id,
                    items=food_items,
                    booking=booking,
                    initial_status=FoodOrder.PENDING,
                )
                booking.food_subtotal = food_order.total_amount
                booking.total_amount = _round2(
                    booking.ticket_subtotal
                    + booking.food_subtotal
                    + booking.convenience_fee
                    + booking.tax_amount
                    - booking.discount_amount
                )
                booking.save(update_fields=["food_subtotal", "total_amount", "updated_at"])

            return booking

    @classmethod
    def confirm_booking(cls, booking: Booking) -> Booking:
        """Finalize booking after simulated payment succeeds (called inside atomic tx)."""
        now = timezone.now()
        locked_booking = Booking.objects.select_for_update().get(id=booking.id)
        if locked_booking.status == Booking.CONFIRMED:
            return locked_booking
        if locked_booking.status != Booking.PENDING:
            raise BookingConflictError(
                f"Cannot confirm booking in status {locked_booking.status}."
            )

        booking_seats = list(
            BookingSeat.objects.select_related("show_seat", "seat")
            .filter(booking=locked_booking, status=BookingSeat.ACTIVE)
            .order_by("show_seat_id")
        )
        show_seat_ids = [bs.show_seat_id for bs in booking_seats]
        locked_show_seats = list(
            ShowSeat.objects.select_for_update()
            .filter(id__in=show_seat_ids)
            .order_by("id")
        )

        for ss in locked_show_seats:
            if ss.status == ShowSeat.BOOKED:
                raise BookingConflictError("One or more seats were already booked.")
            if ss.status == ShowSeat.HELD and ss.locked_by_id != locked_booking.user_id:
                raise BookingConflictError("Seat lock transferred to another user.")

        ShowSeat.objects.filter(id__in=show_seat_ids).update(
            status=ShowSeat.BOOKED,
            locked_by=locked_booking.user,
            hold_expires_at=None,
            version=F("version") + 1,
        )

        if locked_booking.hold_id:
            SeatHold.objects.filter(id=locked_booking.hold_id).update(
                status=SeatHold.CONVERTED, updated_at=now
            )

        FoodOrder.objects.filter(booking=locked_booking, status=FoodOrder.PENDING).update(
            status=FoodOrder.CONFIRMED, updated_at=now
        )

        seat_labels = [f"{bs.seat.row_label}{bs.seat.seat_number}" for bs in booking_seats]
        payload_dict = {
            "booking_code": locked_booking.booking_code,
            "show_id": locked_booking.show_id,
            "seats": seat_labels,
            "total": str(locked_booking.total_amount),
            "issued_at": now.isoformat(),
        }
        qr_payload = json.dumps(payload_dict, separators=(",", ":"), sort_keys=True)
        qr_signature = cls.sign_qr_payload(qr_payload)

        locked_booking.status = Booking.CONFIRMED
        locked_booking.qr_payload = qr_payload
        locked_booking.qr_signature = qr_signature
        locked_booking.save(
            update_fields=["status", "qr_payload", "qr_signature", "updated_at"]
        )

        # Award loyalty points
        if hasattr(locked_booking.user, "profile"):
            profile = locked_booking.user.profile
            profile.loyalty_points += len(booking_seats) * 10
            profile.save(update_fields=["loyalty_points"])

        from apps.notifications.services import NotificationService

        NotificationService.notify_booking_confirmed(locked_booking)
        return locked_booking

    @classmethod
    def cancel_booking(cls, actor, booking_id: int, reason: str = "") -> Booking:
        from apps.payments.models import Payment, Refund

        now = timezone.now()
        with transaction.atomic():
            booking = (
                Booking.objects.select_for_update()
                .select_related("show", "user")
                .get(id=booking_id)
            )
            if booking.user_id != actor.id and not getattr(actor, "is_admin_role", False):
                raise BookingError("You are not authorized to cancel this booking.")
            if booking.status == Booking.CANCELLED:
                return booking
            if booking.status not in (Booking.PENDING, Booking.CONFIRMED):
                raise BookingError(f"Booking in status {booking.status} cannot be cancelled.")
            if booking.show.start_time <= now and not getattr(actor, "is_admin_role", False):
                raise BookingError("Cannot cancel a booking after the show has started.")

            was_confirmed = booking.status == Booking.CONFIRMED
            booking.status = Booking.CANCELLED
            booking.cancellation_reason = reason[:255]
            booking.save(update_fields=["status", "cancellation_reason", "updated_at"])

            # Release active booking seats & show seats
            active_bs = list(
                BookingSeat.objects.select_for_update()
                .filter(booking=booking, status=BookingSeat.ACTIVE)
            )
            show_seat_ids = [bs.show_seat_id for bs in active_bs]
            BookingSeat.objects.filter(id__in=[bs.id for bs in active_bs]).update(
                status=BookingSeat.CANCELLED,
                active_lock_token=None,
            )
            ShowSeat.objects.filter(id__in=show_seat_ids).update(
                status=ShowSeat.AVAILABLE,
                locked_by=None,
                hold_expires_at=None,
                version=F("version") + 1,
            )

            if booking.hold_id:
                SeatHold.objects.filter(
                    id=booking.hold_id, status=SeatHold.ACTIVE
                ).update(status=SeatHold.RELEASED, updated_at=now)

            for food_order in FoodOrder.objects.filter(booking=booking).exclude(
                status=FoodOrder.CANCELLED
            ):
                FoodInventoryService.restock_food_order(food_order, actor=actor)

            if was_confirmed:
                payment = (
                    Payment.objects.select_for_update()
                    .filter(booking=booking, status=Payment.SUCCESS)
                    .first()
                )
                if payment:
                    # 90% refund if > 2 hours before show, else 50%
                    hours_until = (booking.show.start_time - now).total_seconds() / 3600
                    refund_ratio = Decimal("0.90") if hours_until >= 2 else Decimal("0.50")
                    refund_amount = _round2(payment.amount * refund_ratio)
                    Refund.objects.get_or_create(
                        payment=payment,
                        booking=booking,
                        defaults={
                            "refund_ref": f"RFD-{secrets.token_hex(4).upper()}",
                            "amount": refund_amount,
                            "reason": reason or "Customer requested cancellation",
                            "status": Refund.PROCESSED if hours_until >= 2 else Refund.PENDING,
                            "processed_at": now if hours_until >= 2 else None,
                        },
                    )
                    if hours_until >= 2:
                        payment.status = Payment.REFUNDED
                        payment.save(update_fields=["status"])

            from apps.notifications.services import NotificationService

            NotificationService.notify_booking_cancelled(booking)
            return booking
