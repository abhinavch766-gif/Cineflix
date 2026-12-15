from datetime import timedelta

from django.db.models import Count, Q
from rest_framework import serializers

from apps.theatres.models import Screen
from .models import Show, ShowSeat
from .services import materialize_show_seats, validate_no_screen_overlap


class ShowListSerializer(serializers.ModelSerializer):
    movie_title = serializers.CharField(source="movie.title", read_only=True)
    movie_slug = serializers.CharField(source="movie.slug", read_only=True)
    movie_poster = serializers.URLField(source="movie.poster_url", read_only=True)
    screen_name = serializers.CharField(source="screen.name", read_only=True)
    screen_type = serializers.CharField(source="screen.screen_type", read_only=True)
    theatre_id = serializers.IntegerField(source="screen.theatre_id", read_only=True)
    theatre_name = serializers.CharField(source="screen.theatre.name", read_only=True)
    theatre_address = serializers.CharField(source="screen.theatre.address", read_only=True)
    city_id = serializers.IntegerField(source="screen.theatre.city_id", read_only=True)
    city_name = serializers.CharField(source="screen.theatre.city.name", read_only=True)
    available_seats = serializers.IntegerField(read_only=True, default=0)
    total_seats = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Show
        fields = [
            "id",
            "movie",
            "movie_title",
            "movie_slug",
            "movie_poster",
            "screen",
            "screen_name",
            "screen_type",
            "theatre_id",
            "theatre_name",
            "theatre_address",
            "city_id",
            "city_name",
            "start_time",
            "end_time",
            "base_price",
            "language",
            "format",
            "status",
            "available_seats",
            "total_seats",
        ]


class AdminShowCreateUpdateSerializer(serializers.ModelSerializer):
    end_time = serializers.DateTimeField(required=False)

    class Meta:
        model = Show
        fields = [
            "id",
            "movie",
            "screen",
            "start_time",
            "end_time",
            "base_price",
            "language",
            "format",
            "status",
        ]

    def validate(self, attrs):
        movie = attrs.get("movie", getattr(self.instance, "movie", None))
        screen = attrs.get("screen", getattr(self.instance, "screen", None))
        start_time = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end_time = attrs.get("end_time")

        if not end_time and movie and start_time:
            end_time = start_time + timedelta(minutes=movie.runtime_mins + 20)
            attrs["end_time"] = end_time

        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError("end_time must be after start_time.")

        if screen and start_time and end_time:
            try:
                validate_no_screen_overlap(
                    screen,
                    start_time,
                    end_time,
                    exclude_show_id=self.instance.id if self.instance else None,
                )
            except Exception as exc:
                raise serializers.ValidationError(str(exc))

        return attrs

    def create(self, validated_data):
        show = super().create(validated_data)
        materialize_show_seats(show)
        return show


class ShowSeatSerializer(serializers.ModelSerializer):
    row_label = serializers.CharField(source="seat.row_label", read_only=True)
    seat_number = serializers.IntegerField(source="seat.seat_number", read_only=True)
    grid_row = serializers.IntegerField(source="seat.grid_row", read_only=True)
    grid_col = serializers.IntegerField(source="seat.grid_col", read_only=True)
    category_id = serializers.IntegerField(source="seat.category_id", read_only=True)
    category_name = serializers.CharField(source="seat.category.name", read_only=True)
    category_display = serializers.CharField(source="seat.category.display_name", read_only=True)
    category_color = serializers.CharField(source="seat.category.color_hex", read_only=True)
    is_accessible = serializers.BooleanField(source="seat.is_accessible", read_only=True)
    is_held_by_me = serializers.SerializerMethodField()

    class Meta:
        model = ShowSeat
        fields = [
            "id",
            "seat_id",
            "row_label",
            "seat_number",
            "grid_row",
            "grid_col",
            "category_id",
            "category_name",
            "category_display",
            "category_color",
            "is_accessible",
            "status",
            "final_price",
            "hold_expires_at",
            "is_held_by_me",
        ]

    def get_is_held_by_me(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return False
        return obj.status == ShowSeat.HELD and obj.locked_by_id == request.user.id
