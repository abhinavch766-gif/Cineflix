from rest_framework import serializers

from .models import (
    FoodCategory,
    FoodItem,
    FoodOrder,
    FoodOrderItem,
    InventoryMovement,
)


class FoodCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = FoodCategory
        fields = ["id", "name", "display_order"]


class FoodItemSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    theatre_name = serializers.CharField(source="theatre.name", read_only=True)
    is_low_stock = serializers.SerializerMethodField()

    class Meta:
        model = FoodItem
        fields = [
            "id",
            "theatre",
            "theatre_name",
            "category",
            "category_name",
            "name",
            "description",
            "price",
            "is_combo",
            "is_veg",
            "stock_qty",
            "low_stock_threshold",
            "is_low_stock",
            "image_url",
            "is_available",
            "created_at",
        ]

    def get_is_low_stock(self, obj):
        return obj.stock_qty <= obj.low_stock_threshold


class FoodOrderItemSerializer(serializers.ModelSerializer):
    food_item_name = serializers.CharField(source="food_item.name", read_only=True)

    class Meta:
        model = FoodOrderItem
        fields = ["id", "food_item", "food_item_name", "quantity", "unit_price"]


class FoodOrderSerializer(serializers.ModelSerializer):
    items = FoodOrderItemSerializer(many=True, read_only=True)
    theatre_name = serializers.CharField(source="theatre.name", read_only=True)

    class Meta:
        model = FoodOrder
        fields = [
            "id",
            "order_code",
            "booking",
            "theatre",
            "theatre_name",
            "total_amount",
            "status",
            "items",
            "created_at",
        ]


class CreateFoodOrderItemInputSerializer(serializers.Serializer):
    food_item_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, max_value=20)


class CreateFoodOrderSerializer(serializers.Serializer):
    theatre_id = serializers.IntegerField()
    booking_id = serializers.IntegerField(required=False, allow_null=True)
    items = CreateFoodOrderItemInputSerializer(many=True, min_length=1)


class InventoryMovementSerializer(serializers.ModelSerializer):
    food_item_name = serializers.CharField(source="food_item.name", read_only=True)
    theatre_name = serializers.CharField(source="food_item.theatre.name", read_only=True)
    created_by_email = serializers.CharField(
        source="created_by.email", read_only=True, default=None
    )

    class Meta:
        model = InventoryMovement
        fields = [
            "id",
            "food_item",
            "food_item_name",
            "theatre_name",
            "delta_qty",
            "movement_type",
            "reference_id",
            "note",
            "created_by_email",
            "created_at",
        ]
