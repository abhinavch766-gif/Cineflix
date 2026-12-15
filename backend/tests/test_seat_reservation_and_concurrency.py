from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from django.db import close_old_connections
from django.utils import timezone

from apps.seating.models import SeatHold
from apps.seating.services import SeatConflictError, SeatReservationEngine
from apps.shows.models import ShowSeat


@pytest.mark.django_db
def test_expired_hold_is_automatically_released(cinema_setup, customer_user, second_customer):
    show = cinema_setup["show"]
    seat = ShowSeat.objects.filter(show=show, status=ShowSeat.AVAILABLE).first()

    hold = SeatReservationEngine.create_hold(customer_user, show.id, [seat.id])
    assert SeatHold.objects.filter(id=hold.id, status=SeatHold.ACTIVE).exists()

    # Force expiry into the past
    past = timezone.now() - timedelta(minutes=1)
    SeatHold.objects.filter(id=hold.id).update(expires_at=past)
    ShowSeat.objects.filter(id=seat.id).update(hold_expires_at=past)

    # Another customer can now hold the exact same seat
    hold2 = SeatReservationEngine.create_hold(second_customer, show.id, [seat.id])
    hold.refresh_from_db()
    seat.refresh_from_db()

    assert hold.status == SeatHold.EXPIRED
    assert hold2.status == SeatHold.ACTIVE
    assert seat.locked_by_id == second_customer.id


@pytest.mark.django_db(transaction=True)
def test_concurrent_seat_hold_prevents_double_booking(cinema_setup, customer_user, second_customer):
    """
    Critical Concurrency Test:
    Two customers simultaneously attempt to lock the exact same seat on MySQL InnoDB.
    Exactly one must succeed and the other must fail with SeatConflictError.
    """
    show = cinema_setup["show"]
    target_seat = ShowSeat.objects.filter(show=show, status=ShowSeat.AVAILABLE).first()

    def attempt_hold(user):
        close_old_connections()
        try:
            hold = SeatReservationEngine.create_hold(user, show.id, [target_seat.id])
            return ("SUCCESS", str(hold.hold_token))
        except SeatConflictError as exc:
            return ("CONFLICT", str(exc))
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        f1 = executor.submit(attempt_hold, customer_user)
        f2 = executor.submit(attempt_hold, second_customer)
        results = [f1.result(), f2.result()]

    statuses = sorted(r[0] for r in results)
    assert statuses == ["CONFLICT", "SUCCESS"], f"Unexpected concurrent outcomes: {results}"
    assert SeatHold.objects.filter(show=show, status=SeatHold.ACTIVE).count() == 1
