from django.db import models


class PricingRule(models.Model):
    PEAK_HOUR = "PEAK_HOUR"
    WEEKEND = "WEEKEND"
    OCCUPANCY = "OCCUPANCY"
    DEMAND = "DEMAND"
    SCREEN_TYPE = "SCREEN_TYPE"
    FLAT_PROMO = "FLAT_PROMO"
    RULE_TYPE_CHOICES = [
        (PEAK_HOUR, "Peak Hour"),
        (WEEKEND, "Weekend"),
        (OCCUPANCY, "Occupancy Surge"),
        (DEMAND, "Booking Demand"),
        (SCREEN_TYPE, "Screen Format"),
        (FLAT_PROMO, "Flat Adjustment / Promo"),
    ]

    name = models.CharField(max_length=120)
    rule_type = models.CharField(max_length=24, choices=RULE_TYPE_CHOICES, db_index=True)
    theatre = models.ForeignKey(
        "theatres.Theatre",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="pricing_rules",
    )
    screen_type = models.CharField(max_length=16, blank=True)
    category = models.ForeignKey(
        "seating.SeatCategory",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="pricing_rules",
    )
    multiplier = models.DecimalField(max_digits=5, decimal_places=3, default=1.000)
    flat_adjustment = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    min_price = models.DecimalField(max_digits=8, decimal_places=2, default=100.00)
    max_price = models.DecimalField(max_digits=8, decimal_places=2, default=2500.00)
    priority = models.PositiveSmallIntegerField(default=10)
    conditions = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pricing_rules"
        ordering = ["priority", "id"]

    def __str__(self):
        return f"{self.name} ({self.rule_type} x{self.multiplier})"


class ShowPricing(models.Model):
    show = models.ForeignKey(
        "shows.Show", on_delete=models.CASCADE, related_name="show_pricings"
    )
    category = models.ForeignKey(
        "seating.SeatCategory", on_delete=models.CASCADE, related_name="show_pricings"
    )
    base_price = models.DecimalField(max_digits=8, decimal_places=2)
    computed_price = models.DecimalField(max_digits=8, decimal_places=2)
    manual_override_price = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    applied_rules_breakdown = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "show_pricing"
        constraints = [
            models.UniqueConstraint(fields=["show", "category"], name="uq_show_category_pricing"),
        ]

    @property
    def effective_price(self):
        return (
            self.manual_override_price
            if self.manual_override_price is not None
            else self.computed_price
        )

    def __str__(self):
        return f"Show#{self.show_id} {self.category.name}: ₹{self.effective_price}"
