from django.conf import settings
from django.db import models


class FoodCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    display_order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = "food_categories"
        verbose_name_plural = "Food Categories"
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name


class FoodItem(models.Model):
    theatre = models.ForeignKey(
        "theatres.Theatre", on_delete=models.CASCADE, related_name="food_items"
    )
    category = models.ForeignKey(
        FoodCategory, on_delete=models.PROTECT, related_name="items"
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    is_combo = models.BooleanField(default=False)
    is_veg = models.BooleanField(default=True)
    stock_qty = models.PositiveIntegerField(default=50)
    low_stock_threshold = models.PositiveIntegerField(default=10)
    image_url = models.URLField(max_length=600, blank=True)
    is_available = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "food_items"
        ordering = ["category__display_order", "name"]
        indexes = [
            models.Index(fields=["theatre", "is_available"], name="idx_food_theatre_avail"),
        ]

    def __str__(self):
        return f"{self.name} ({self.theatre.name})"


class FoodOrder(models.Model):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    PREPARING = "PREPARING"
    READY = "READY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (CONFIRMED, "Confirmed"),
        (PREPARING, "Preparing"),
        (READY, "Ready for Pickup"),
        (DELIVERED, "Delivered"),
        (CANCELLED, "Cancelled"),
    ]

    booking = models.ForeignKey(
        "bookings.Booking",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="food_orders",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="food_orders"
    )
    theatre = models.ForeignKey(
        "theatres.Theatre", on_delete=models.PROTECT, related_name="food_orders"
    )
    order_code = models.CharField(max_length=32, unique=True, db_index=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=PENDING, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "food_orders"
        ordering = ["-created_at"]

    def __str__(self):
        return f"FoodOrder<{self.order_code}> ({self.status})"


class FoodOrderItem(models.Model):
    food_order = models.ForeignKey(
        FoodOrder, on_delete=models.CASCADE, related_name="items"
    )
    food_item = models.ForeignKey(
        FoodItem, on_delete=models.PROTECT, related_name="order_items"
    )
    quantity = models.PositiveSmallIntegerField()
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        db_table = "food_order_items"

    def __str__(self):
        return f"{self.quantity}x {self.food_item.name}"


class InventoryMovement(models.Model):
    SALE = "SALE"
    RESTOCK = "RESTOCK"
    ADJUSTMENT = "ADJUSTMENT"
    CANCELLATION_RETURN = "CANCELLATION_RETURN"
    TYPE_CHOICES = [
        (SALE, "Sale"),
        (RESTOCK, "Restock"),
        (ADJUSTMENT, "Manual Adjustment"),
        (CANCELLATION_RETURN, "Cancellation Return"),
    ]

    food_item = models.ForeignKey(
        FoodItem, on_delete=models.CASCADE, related_name="inventory_movements"
    )
    delta_qty = models.IntegerField()
    movement_type = models.CharField(max_length=24, choices=TYPE_CHOICES)
    reference_id = models.CharField(max_length=64, blank=True)
    note = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "inventory_movements"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.food_item.name}: {self.delta_qty:+d} ({self.movement_type})"
