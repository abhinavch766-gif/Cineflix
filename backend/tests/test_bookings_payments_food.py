import uuid

import pytest

from apps.bookings.models import Booking, BookingSeat
from apps.food.models import FoodItem, InventoryMovement
from apps.payments.models import Payment, Refund
from apps.shows.models import ShowSeat


@pytest.mark.django_db
def test_full_booking_payment_failure_retry_qr_pdf_and_cancel_workflow(
    api_client, cinema_setup, customer_user, admin_user
):
    show = cinema_setup["show"]
    food_item = cinema_setup["food_item"]
    seats = list(ShowSeat.objects.filter(show=show, status=ShowSeat.AVAILABLE)[:2])
    initial_stock = food_item.stock_qty

    api_client.force_authenticate(user=customer_user)

    # 1. Hold 2 seats
    hold_resp = api_client.post(
        "/api/seating/holds/",
        {"show_id": show.id, "show_seat_ids": [s.id for s in seats]},
        format="json",
    )
    assert hold_resp.status_code == 201
    hold_token = hold_resp.data["hold_token"]

    # 2. Create pending booking with F&B combo
    booking_resp = api_client.post(
        "/api/bookings/",
        {
            "hold_token": hold_token,
            "idempotency_key": f"idem-b-{uuid.uuid4()}",
            "food_items": [{"food_item_id": food_item.id, "quantity": 2}],
        },
        format="json",
    )
    assert booking_resp.status_code == 201
    booking_id = booking_resp.data["id"]

    food_item.refresh_from_db()
    assert food_item.stock_qty == initial_stock - 2

    # 3. Simulate payment failure first
    fail_resp = api_client.post(
        "/api/payments/checkout/",
        {
            "booking_id": booking_id,
            "method": "UPI",
            "idempotency_key": f"idem-p-fail-{uuid.uuid4()}",
            "simulate_outcome": "INSUFFICIENT_FUNDS",
        },
        format="json",
    )
    assert fail_resp.status_code == 402
    assert fail_resp.data["payment"]["status"] == Payment.FAILED

    # 4. Retry payment with SUCCESS + verify idempotency replay
    idem_success = f"idem-p-ok-{uuid.uuid4()}"
    ok_resp = api_client.post(
        "/api/payments/checkout/",
        {
            "booking_id": booking_id,
            "method": "CARD",
            "card_last4": "4242",
            "idempotency_key": idem_success,
            "simulate_outcome": "SUCCESS",
        },
        format="json",
    )
    assert ok_resp.status_code == 200
    assert ok_resp.data["booking"]["status"] == Booking.CONFIRMED
    assert ok_resp.data["idempotent_replay"] is False

    replay_resp = api_client.post(
        "/api/payments/checkout/",
        {
            "booking_id": booking_id,
            "method": "CARD",
            "idempotency_key": idem_success,
            "simulate_outcome": "SUCCESS",
        },
        format="json",
    )
    assert replay_resp.status_code == 200
    assert replay_resp.data["idempotent_replay"] is True
    assert Payment.objects.filter(booking_id=booking_id, status=Payment.SUCCESS).count() == 1

    # 5. Verify PDF generation & QR signature verification
    pdf_resp = api_client.get(f"/api/bookings/{booking_id}/pdf/")
    assert pdf_resp.status_code == 200
    assert pdf_resp["Content-Type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")

    qr_payload = ok_resp.data["booking"]["qr_payload"]
    qr_sig = ok_resp.data["booking"]["qr_signature"]

    api_client.force_authenticate(user=admin_user)
    verify_resp = api_client.post(
        "/api/bookings/verify-qr/",
        {"qr_payload": qr_payload, "qr_signature": qr_sig, "mark_checked_in": True},
        format="json",
    )
    assert verify_resp.status_code == 200
    assert verify_resp.data["valid"] is True

    # 6. Cancel booking -> seats return to AVAILABLE, food restocked, refund created
    api_client.force_authenticate(user=customer_user)
    cancel_resp = api_client.post(
        f"/api/bookings/{booking_id}/cancel/",
        {"reason": "Unable to attend"},
        format="json",
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.data["status"] == Booking.CANCELLED

    for s in seats:
        s.refresh_from_db()
        assert s.status == ShowSeat.AVAILABLE

    food_item.refresh_from_db()
    assert food_item.stock_qty == initial_stock
    assert InventoryMovement.objects.filter(
        food_item=food_item, movement_type=InventoryMovement.CANCELLATION_RETURN
    ).exists()
    assert Refund.objects.filter(booking_id=booking_id).exists()
    assert BookingSeat.objects.filter(booking_id=booking_id, active_lock_token__isnull=False).count() == 0
