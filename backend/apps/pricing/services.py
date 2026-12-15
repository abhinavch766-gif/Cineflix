from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List

from django.db.models import Q
from django.utils import timezone

from apps.seating.models import SeatCategory
from .models import PricingRule, ShowPricing


class DynamicPricingEngine:
    """
    Configurable Rule-Based Dynamic Pricing Engine.
    Combines seat category, showtime/peak hours, weekend, occupancy %,
    recent demand velocity, and admin overrides within clamped min/max bounds.
    """

    DEFAULT_MIN_PRICE = Decimal("90.00")
    DEFAULT_MAX_PRICE = Decimal("2500.00")

    @staticmethod
    def _round_money(val: Decimal) -> Decimal:
        # Round to nearest ₹5 or 2 decimal places for clean cinema ticket pricing
        rounded = (val / Decimal("5")).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * Decimal("5")
        return rounded.quantize(Decimal("0.01"))

    @classmethod
    def _compute_show_metrics(cls, show) -> Dict[str, Any]:
        from apps.bookings.models import Booking
        from apps.shows.models import ShowSeat

        total = show.show_seats.count()
        if total > 0:
            occupied = show.show_seats.filter(
                status__in=[ShowSeat.BOOKED, ShowSeat.HELD]
            ).count()
            occupancy_ratio = occupied / total
        else:
            occupancy_ratio = 0.0

        recent_cutoff = timezone.now() - timedelta(hours=2)
        recent_bookings = Booking.objects.filter(
            show=show,
            status=Booking.CONFIRMED,
            created_at__gte=recent_cutoff,
        ).count()

        local_dt = timezone.localtime(show.start_time)
        return {
            "occupancy_ratio": occupancy_ratio,
            "recent_bookings_2h": recent_bookings,
            "hour": local_dt.hour,
            "weekday": local_dt.weekday(),  # 0=Mon .. 6=Sun
            "screen_type": show.screen.screen_type,
            "theatre_id": show.screen.theatre_id,
        }

    @classmethod
    def _rule_matches(cls, rule: PricingRule, category: SeatCategory, metrics: Dict[str, Any]) -> bool:
        if rule.theatre_id and rule.theatre_id != metrics["theatre_id"]:
            return False
        if rule.screen_type and rule.screen_type.upper() != metrics["screen_type"].upper():
            return False
        if rule.category_id and rule.category_id != category.id:
            return False

        cond = rule.conditions or {}
        if rule.rule_type == PricingRule.PEAK_HOUR:
            start_h = int(cond.get("start_hour", 18))
            end_h = int(cond.get("end_hour", 23))
            return start_h <= metrics["hour"] <= end_h
        if rule.rule_type == PricingRule.WEEKEND:
            days = cond.get("days", [4, 5, 6])  # Fri, Sat, Sun
            return metrics["weekday"] in days
        if rule.rule_type == PricingRule.OCCUPANCY:
            min_occ = float(cond.get("min_occupancy", 0.60))
            max_occ = float(cond.get("max_occupancy", 1.01))
            return min_occ <= metrics["occupancy_ratio"] < max_occ
        if rule.rule_type == PricingRule.DEMAND:
            min_recent = int(cond.get("min_bookings_2h", 3))
            return metrics["recent_bookings_2h"] >= min_recent
        if rule.rule_type == PricingRule.SCREEN_TYPE:
            return True
        if rule.rule_type == PricingRule.FLAT_PROMO:
            return True
        return False

    @classmethod
    def compute_show_category_prices(cls, show, persist: bool = True) -> Dict[int, Dict[str, Any]]:
        metrics = cls._compute_show_metrics(show)
        categories = list(SeatCategory.objects.all().order_by("display_order"))
        rules = list(
            PricingRule.objects.filter(is_active=True)
            .filter(Q(theatre__isnull=True) | Q(theatre_id=metrics["theatre_id"]))
            .order_by("priority", "id")
        )
        existing_overrides = {
            sp.category_id: sp.manual_override_price
            for sp in ShowPricing.objects.filter(show=show)
        }

        result: Dict[int, Dict[str, Any]] = {}
        base = Decimal(str(show.base_price))

        for cat in categories:
            price = base * Decimal(str(cat.base_multiplier))
            breakdown: List[Dict[str, Any]] = [
                {
                    "factor": "Base Show Price",
                    "value": str(base),
                },
                {
                    "factor": f"Category ({cat.display_name})",
                    "multiplier": str(cat.base_multiplier),
                },
            ]

            min_bound = cls.DEFAULT_MIN_PRICE
            max_bound = cls.DEFAULT_MAX_PRICE

            if rules:
                for rule in rules:
                    if cls._rule_matches(rule, cat, metrics):
                        if rule.multiplier != Decimal("1.000"):
                            price *= rule.multiplier
                        if rule.flat_adjustment != Decimal("0.00"):
                            price += rule.flat_adjustment
                        min_bound = max(min_bound, rule.min_price)
                        max_bound = min(max_bound, rule.max_price)
                        breakdown.append(
                            {
                                "factor": rule.name,
                                "rule_type": rule.rule_type,
                                "multiplier": str(rule.multiplier),
                                "flat_adjustment": str(rule.flat_adjustment),
                            }
                        )
            else:
                # Sensible built-in baseline dynamics if no DB rules configured yet
                if 18 <= metrics["hour"] <= 23:
                    price *= Decimal("1.15")
                    breakdown.append({"factor": "Evening Peak Show", "multiplier": "1.15"})
                elif metrics["hour"] < 12:
                    price *= Decimal("0.85")
                    breakdown.append({"factor": "Morning Matinee Discount", "multiplier": "0.85"})

                if metrics["weekday"] in (4, 5, 6):
                    price *= Decimal("1.10")
                    breakdown.append({"factor": "Weekend Surge", "multiplier": "1.10"})

                if metrics["occupancy_ratio"] >= 0.70:
                    price *= Decimal("1.20")
                    breakdown.append({"factor": "High Occupancy (>=70%)", "multiplier": "1.20"})
                elif metrics["occupancy_ratio"] >= 0.45:
                    price *= Decimal("1.10")
                    breakdown.append({"factor": "Moderate Occupancy (>=45%)", "multiplier": "1.10"})

            if min_bound > max_bound:
                min_bound, max_bound = cls.DEFAULT_MIN_PRICE, cls.DEFAULT_MAX_PRICE

            clamped = max(min_bound, min(max_bound, cls._round_money(price)))
            override_val = existing_overrides.get(cat.id)
            final_price = override_val if override_val is not None else clamped

            if persist:
                ShowPricing.objects.update_or_create(
                    show=show,
                    category=cat,
                    defaults={
                        "base_price": base,
                        "computed_price": clamped,
                        "applied_rules_breakdown": breakdown,
                    },
                )

            result[cat.id] = {
                "category_id": cat.id,
                "category_name": cat.name,
                "display_name": cat.display_name,
                "color_hex": cat.color_hex,
                "computed_price": clamped,
                "final_price": final_price,
                "is_override": override_val is not None,
                "breakdown": breakdown,
                "occupancy_percent": round(metrics["occupancy_ratio"] * 100, 1),
            }

        return result

    @classmethod
    def refresh_show_seat_prices(cls, show) -> Dict[int, Dict[str, Any]]:
        """Recompute dynamic category pricing and sync AVAILABLE ShowSeat prices."""
        from apps.shows.models import ShowSeat

        pricing_map = cls.compute_show_category_prices(show, persist=True)
        for cat_id, info in pricing_map.items():
            ShowSeat.objects.filter(
                show=show,
                seat__category_id=cat_id,
                status=ShowSeat.AVAILABLE,
            ).update(final_price=info["final_price"])
        return pricing_map
