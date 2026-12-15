from rest_framework import serializers

from apps.food.serializers import FoodOrderSerializer
from .models import Booking, BookingSeat


class BookingSeatSerializer(serializers.ModelSerializer):
    row_label = serializers.CharField(source="seat.row_label", read_only=True)
    seat_number = serializers.IntegerField(source="seat.seat_number", read_only=True)
    category_name = serializers.CharField(source="seat.category.display_name", read_only=True)

    class Meta:
        model = BookingSeat
        fields = [
            "id",
            "show_seat",
            "row_label",
            "seat_number",
            "category_name",
            "unit_price",
            "status",
        ]


class BookingSerializer(serializers.ModelSerializer):
    movie_id = serializers.IntegerField(source="show.movie_id", read_only=True)
    movie_title = serializers.CharField(source="show.movie.title", read_only=True)
    movie_poster = serializers.URLField(source="show.movie.poster_url", read_only=True)
    theatre_name = serializers.CharField(source="show.screen.theatre.name", read_only=True)
    city_name = serializers.CharField(source="show.screen.theatre.city.name", read_only=True)
    screen_name = serializers.CharField(source="show.screen.name", read_only=True)
    show_start_time = serializers.DateTimeField(source="show.start_time", read_only=True)
    show_format = serializers.CharField(source="show.format", read_only=True)
    show_language = serializers.CharField(source="show.language", read_only=True)
    customer_email = serializers.EmailField(source="user.email", read_only=True)
    customer_name = serializers.CharField(source="user.full_name", read_only=True)
    seats = BookingSeatSerializer(source="booking_seats", many=True, read_only=True)
    food_orders = FoodOrderSerializer(many=True, read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "booking_code",
            "user",
            "customer_email",
            "customer_name",
            "show",
            "movie_id",
            "movie_title",
            "movie_poster",
            "theatre_name",
            "city_name",
            "screen_name",
            "show_start_time",
            "show_format",
            "show_language",
            "hold",
            "idempotency_key",
            "ticket_subtotal",
            "food_subtotal",
            "convenience_fee",
            "tax_amount",
            "discount_amount",
            "total_amount",
            "status",
            "qr_payload",
            "qr_signature",
            "checked_in_at",
            "cancellation_reason",
            "seats",
            "food_orders",
            "created_at",
        ]


class CreateBookingInputSerializer(serializers.Serializer):
    hold_token = serializers.UUIDField()
    idempotency_key = serializers.CharField(max_length=128)
    food_items = serializers.ListField(
        child=serializers.DictField(), required=False, default=list
    )


class VerifyQRSerializer(serializers.Serializer):
    qr_payload = serializers.CharField()
    qr_signature = serializers.CharField()
    mark_checked_in = serializers.BooleanField(default=False)
