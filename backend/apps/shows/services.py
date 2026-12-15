from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.seating.models import Seat
from apps.seating.services import generate_screen_layout
from .models import Show, ShowSeat


def validate_no_screen_overlap(screen, start_time, end_time, exclude_show_id=None):
    """Ensure no two active shows on the same screen overlap (including a 15-minute buffer)."""
    buffer = timedelta(minutes=15)
    qs = Show.objects.filter(
        screen=screen,
        status=Show.SCHEDULED,
        start_time__lt=end_time + buffer,
        end_time__gt=start_time - buffer,
    )
    if exclude_show_id:
        qs = qs.exclude(id=exclude_show_id)
    if qs.exists():
        raise ValidationError(
            "Screen already has an overlapping show within the 15-minute turnover buffer."
        )


def materialize_show_seats(show: Show) -> int:
    """Create ShowSeat inventory for every active physical seat on the show's screen."""
    if not show.screen.seats.exists():
        generate_screen_layout(show.screen)

    if show.show_seats.exists():
        return show.show_seats.count()

    from apps.pricing.services import DynamicPricingEngine

    category_prices = DynamicPricingEngine.compute_show_category_prices(show)
    physical_seats = list(
        Seat.objects.select_related("category")
        .filter(screen=show.screen, is_active=True, is_aisle_gap=False)
        .order_by("grid_row", "grid_col")
    )

    to_create = []
    for seat in physical_seats:
        price_info = category_prices.get(seat.category_id)
        price = price_info["final_price"] if price_info else show.base_price
        to_create.append(
            ShowSeat(
                show=show,
                seat=seat,
                status=ShowSeat.AVAILABLE,
                final_price=price,
            )
        )

    with transaction.atomic():
        ShowSeat.objects.bulk_create(to_create)
    return len(to_create)
