from rest_framework import serializers

from .models import City, Screen, Theatre


class CitySerializer(serializers.ModelSerializer):
    theatres_count = serializers.IntegerField(source="theatres.count", read_only=True)

    class Meta:
        model = City
        fields = ["id", "name", "state", "country", "is_active", "theatres_count"]


class ScreenSerializer(serializers.ModelSerializer):
    theatre_name = serializers.CharField(source="theatre.name", read_only=True)

    class Meta:
        model = Screen
        fields = [
            "id",
            "theatre",
            "theatre_name",
            "name",
            "screen_type",
            "total_rows",
            "total_cols",
            "seat_capacity",
            "sound_system",
            "is_active",
        ]
        read_only_fields = ["seat_capacity"]


class TheatreSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)
    screens = ScreenSerializer(many=True, read_only=True)

    class Meta:
        model = Theatre
        fields = [
            "id",
            "city",
            "city_name",
            "name",
            "slug",
            "address",
            "pincode",
            "latitude",
            "longitude",
            "amenities",
            "contact_phone",
            "is_active",
            "screens",
            "created_at",
        ]
        read_only_fields = ["id", "slug", "created_at"]
