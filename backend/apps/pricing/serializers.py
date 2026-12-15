from rest_framework import serializers

from .models import PricingRule, ShowPricing


class PricingRuleSerializer(serializers.ModelSerializer):
    theatre_name = serializers.CharField(source="theatre.name", read_only=True, default=None)
    category_name = serializers.CharField(source="category.display_name", read_only=True, default=None)

    class Meta:
        model = PricingRule
        fields = [
            "id",
            "name",
            "rule_type",
            "theatre",
            "theatre_name",
            "screen_type",
            "category",
            "category_name",
            "multiplier",
            "flat_adjustment",
            "min_price",
            "max_price",
            "priority",
            "conditions",
            "is_active",
            "created_at",
        ]


class ShowPricingSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.display_name", read_only=True)
    effective_price = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model = ShowPricing
        fields = [
            "id",
            "show",
            "category",
            "category_name",
            "base_price",
            "computed_price",
            "manual_override_price",
            "effective_price",
            "applied_rules_breakdown",
            "updated_at",
        ]
