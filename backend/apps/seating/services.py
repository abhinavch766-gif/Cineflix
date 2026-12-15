import string
from datetime import timedelta
from typing import List

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import Seat, SeatCategory, SeatHold


class SeatReservationError(Exception):
    """Base error for seat reservation engine."""


class SeatConflictError(SeatReservationError):
    """Raised when one or more requested seats are unavailable or held by another user."""


class HoldNotFoundError(SeatReservationError):
    """Raised when a seat hold cannot be found."""


class HoldExpiredError(SeatReservationError):
    """Raised when a seat hold has expired."""


def generate_screen_layout(screen, recreate: bool = False) -> List[Seat]:
    """Generate a realistic auditorium seat layout with aisles and tiered categories."""
    if screen.seats.exists() and not recreate:
        return list(screen.seats.all())

    if recreate:
        screen.seats.all().delete()

    standard, _ = SeatCategory.objects.get_or_create(
        name=SeatCategory.STANDARD,
        defaults={"display_name": "Standard", "base_multiplier": 1.00, "color_hex": "#10B981", "display_order": 1},
    )
    premium, _ = SeatCategory.objects.get_or_create(
        name=SeatCategory.PREMIUM,
        defaults={"display_name": "Premium", "base_multiplier": 1.35, "color_hex": "#3B82F6", "display_order": 2},
    )
    recliner, _ = SeatCategory.objects.get_or_create(
        name=SeatCategory.RECLINER,
        defaults={"display_name": "Recliner VIP", "base_multiplier": 1.85, "color_hex": "#F59E0B", "display_order": 3},
    )

    rows = max(4, min(screen.total_rows, 20))
    cols = max(6, min(screen.total_cols, 24))
    has_center_aisle = cols >= 8
    aisle_col = cols // 2 if has_center_aisle else -1

    created_seats: List[Seat] = []
    active_count = 0

    with transaction.atomic():
        for r_idx in range(rows):
            row_label = string.ascii_uppercase[r_idx]
            ratio = (r_idx + 1) / rows
            if ratio <= 0.38:
                category = standard
            elif ratio <= 0.80:
                category = premium
            else:
                category = recliner

            seat_num = 1
            for c_idx in range(cols):
                is_aisle = c_idx == aisle_col
                is_accessible = (r_idx == 0) and (c_idx in (0, cols - 1)) and not is_aisle
                seat = Seat(
                    screen=screen,
                    category=category,
                    row_label=row_label,
                    seat_number=0 if is_aisle else seat_num,
                    grid_row=r_idx + 1,
                    grid_col=c_idx + 1,
                    is_aisle_gap=is_aisle,
                    is_accessible=is_accessible,
                    is_active=not is_aisle,
                )
                if is_aisle:
                    # Ensure unique (screen, row_label, seat_number) for aisle placeholders
                    seat.seat_number = 900 + c_idx
                else:
                    seat_num += 1
                    active_count += 1
                created_seats.append(seat)

        Seat.objects.bulk_create(created_seats)
        screen.seat_capacity = active_count
        screen.save(update_fields=["seat_capacity"])

    return list(screen.seats.all())


class SeatReservationEngine:
    """
    Transactional Seat Reservation Engine backed by MySQL InnoDB row-level locks.
    Guarantees strict prevention of double-booking under concurrent requests.
    """

    MAX_SEATS_PER_HOLD = 10

    @staticmethod
    def release_expired_holds(show_id: int = None) -> int:
        from apps.shows.models import ShowSeat

        now = timezone.now()
        with transaction.atomic():
            seat_qs = ShowSeat.objects.filter(
                status=ShowSeat.HELD,
                hold_expires_at__lt=now,
            )
            if show_id is not None:
                seat_qs = seat_qs.filter(show_id=show_id)

            released_count = seat_qs.update(
                status=ShowSeat.AVAILABLE,
                locked_by=None,
                hold_expires_at=None,
                version=F("version") + 1,
            )

            hold_qs = SeatHold.objects.filter(
                status=SeatHold.ACTIVE,
                expires_at__lt=now,
            )
            if show_id is not None:
                hold_qs = hold_qs.filter(show_id=show_id)
            hold_qs.update(status=SeatHold.EXPIRED, updated_at=now)

        return released_count

    @classmethod
    def create_hold(cls, user, show_id: int, show_seat_ids: List[int]) -> SeatHold:
        from apps.shows.models import Show, ShowSeat
        from apps.pricing.services import DynamicPricingEngine

        clean_ids = sorted(set(int(sid) for sid in show_seat_ids))
        if not clean_ids:
            raise SeatReservationError("At least one seat must be selected.")
        if len(clean_ids) > cls.MAX_SEATS_PER_HOLD:
            raise SeatReservationError(
                f"You can hold at most {cls.MAX_SEATS_PER_HOLD} seats per transaction."
            )

        now = timezone.now()
        hold_duration = timedelta(seconds=settings.SEAT_HOLD_DURATION_SECONDS)
        expires_at = now + hold_duration

        with transaction.atomic():
            show = Show.objects.select_related("screen", "movie").filter(id=show_id).first()
            if not show or show.status != Show.SCHEDULED:
                raise SeatReservationError("Show is unavailable or has been cancelled.")
            if show.start_time <= now:
                raise SeatReservationError("Booking window for this show has closed.")

            # Clean expired holds for this show first
            ShowSeat.objects.filter(
                show_id=show_id,
                status=ShowSeat.HELD,
                hold_expires_at__lt=now,
            ).update(
                status=ShowSeat.AVAILABLE,
                locked_by=None,
                hold_expires_at=None,
                version=F("version") + 1,
            )
            SeatHold.objects.filter(
                show_id=show_id,
                status=SeatHold.ACTIVE,
                expires_at__lt=now,
            ).update(status=SeatHold.EXPIRED, updated_at=now)

            # Lock requested seats in deterministic ID order to prevent deadlocks
            locked_seats = list(
                ShowSeat.objects.select_for_update()
                .select_related("seat", "seat__category")
                .filter(show_id=show_id, id__in=clean_ids)
                .order_by("id")
            )

            if len(locked_seats) != len(clean_ids):
                raise SeatReservationError("One or more selected seats do not belong to this show.")

            conflicts = []
            for ss in locked_seats:
                if ss.status in (ShowSeat.BOOKED, ShowSeat.BLOCKED):
                    conflicts.append(f"{ss.seat.row_label}{ss.seat.seat_number}")
                elif (
                    ss.status == ShowSeat.HELD
                    and ss.locked_by_id != user.id
                    and ss.hold_expires_at is not None
                    and ss.hold_expires_at >= now
                ):
                    conflicts.append(f"{ss.seat.row_label}{ss.seat.seat_number}")

            if conflicts:
                raise SeatConflictError(
                    f"Seats already held or booked: {', '.join(conflicts)}"
                )

            # Release any previous active holds by this user for this show before issuing the new hold
            ShowSeat.objects.filter(
                show_id=show_id,
                status=ShowSeat.HELD,
                locked_by=user,
            ).exclude(id__in=clean_ids).update(
                status=ShowSeat.AVAILABLE,
                locked_by=None,
                hold_expires_at=None,
                version=F("version") + 1,
            )
            SeatHold.objects.filter(
                show_id=show_id,
                user=user,
                status=SeatHold.ACTIVE,
            ).update(status=SeatHold.RELEASED, updated_at=now)

            # Compute current dynamic prices per category and persist on ShowSeat
            category_prices = DynamicPricingEngine.compute_show_category_prices(show)
            for ss in locked_seats:
                cat_id = ss.seat.category_id
                ss.status = ShowSeat.HELD
                ss.locked_by = user
                ss.hold_expires_at = expires_at
                if cat_id in category_prices:
                    ss.final_price = category_prices[cat_id]["final_price"]
                ss.version += 1
                ss.save(
                    update_fields=[
                        "status",
                        "locked_by",
                        "hold_expires_at",
                        "final_price",
                        "version",
                    ]
                )

            hold = SeatHold.objects.create(
                show=show,
                user=user,
                seat_ids=clean_ids,
                expires_at=expires_at,
                status=SeatHold.ACTIVE,
            )
            return hold

    @classmethod
    def release_hold(cls, user, hold_token) -> bool:
        from apps.shows.models import ShowSeat

        now = timezone.now()
        with transaction.atomic():
            hold = SeatHold.objects.select_for_update().filter(hold_token=hold_token).first()
            if not hold:
                raise HoldNotFoundError("Seat hold not found.")
            if hold.user_id != user.id and not getattr(user, "is_admin_role", False):
                raise SeatReservationError("You do not own this seat hold.")
            if hold.status != SeatHold.ACTIVE:
                return False

            ShowSeat.objects.filter(
                show_id=hold.show_id,
                id__in=hold.seat_ids,
                status=ShowSeat.HELD,
                locked_by_id=hold.user_id,
            ).update(
                status=ShowSeat.AVAILABLE,
                locked_by=None,
                hold_expires_at=None,
                version=F("version") + 1,
            )
            hold.status = SeatHold.RELEASED
            hold.updated_at = now
            hold.save(update_fields=["status", "updated_at"])
            return True
