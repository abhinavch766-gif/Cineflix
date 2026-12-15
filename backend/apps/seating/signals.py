from decimal import Decimal
from django.db import transaction


def ensure_default_seat_categories(sender, **kwargs):
    from .models import SeatCategory

    defaults = [
        (SeatCategory.STANDARD, "Standard", Decimal("1.00"), "#10B981", 1),
        (SeatCategory.PREMIUM, "Premium", Decimal("1.35"), "#3B82F6", 2),
        (SeatCategory.RECLINER, "Recliner VIP", Decimal("1.85"), "#F59E0B", 3),
    ]
    with transaction.atomic():
        for name, display_name, mult, color, order in defaults:
            SeatCategory.objects.get_or_create(
                name=name,
                defaults={
                    "display_name": display_name,
                    "base_multiplier": mult,
                    "color_hex": color,
                    "display_order": order,
                },
            )
