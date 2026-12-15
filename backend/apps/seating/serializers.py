from rest_framework import serializers

from .models import Seat, SeatCategory, SeatHold


class SeatCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SeatCategory
        fields = ["id", "name", "display_name", "base_multiplier", "color_hex", "display_order"]


class SeatSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_display = serializers.CharField(source="category.display_name", read_only=True)
    category_color = serializers.CharField(source="category.color_hex", read_only=True)

    class Meta:
        model = Seat
        fields = [
            "id",
            "screen",
            "category",
            "category_name",
            "category_display",
            "category_color",
            "row_label",
            "seat_number",
            "grid_row",
            "grid_col",
            "is_aisle_gap",
            "is_accessible",
            "is_active",
        ]


class CreateSeatHoldSerializer(serializers.Serializer):
    show_id = serializers.IntegerField()
    show_seat_ids = serializers.ListField(
        child=serializers.IntegerField(), min_length=1, max_length=10
    )


class SeatHoldSerializer(serializers.ModelSerializer):
    remaining_seconds = serializers.SerializerMethodField()
    seats = serializers.SerializerMethodField()

    class Meta:
        model = SeatHold
        fields = [
            "hold_token",
            "show",
            "seat_ids",
            "expires_at",
            "remaining_seconds",
            "status",
            "seats",
            "created_at",
        ]

    def get_remaining_seconds(self, obj):
        from django.utils import timezone

        if obj.status != SeatHold.ACTIVE:
            return 0
        delta = (obj.expires_at - timezone.now()).total_seconds()
        return max(0, int(delta))

    def get_seats(self, obj):
        from apps.shows.models import ShowSeat

        show_seats = (
            ShowSeat.objects.select_related("seat", "seat__category")
            .filter(show_id=obj.show_id, id__in=obj.seat_ids)
            .order_by("seat__grid_row", "seat__grid_col")
        )
        return [
            {
                "show_seat_id": ss.id,
                "label": f"{ss.seat.row_label}{ss.seat.seat_number}",
                "category": ss.seat.category.name,
                "category_display": ss.seat.category.display_name,
                "price": str(ss.final_price),
            }
            for ss in show_seats
        ]
