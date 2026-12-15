import secrets
from decimal import Decimal
from typing import Any, Dict, List

from django.db import transaction

from .models import FoodItem, FoodOrder, FoodOrderItem, InventoryMovement


class FoodStockError(Exception):
    """Raised when requested food quantity exceeds available theatre stock."""


class FoodInventoryService:
    """Atomic, theatre-scoped food ordering and inventory management."""

    @staticmethod
    def _generate_order_code() -> str:
        return f"CNFB-{secrets.token_hex(4).upper()}"

    @classmethod
    def create_food_order(
        cls,
        user,
        theatre_id: int,
        items: List[Dict[str, Any]],
        booking=None,
        initial_status: str = FoodOrder.PENDING,
    ) -> FoodOrder:
        if not items:
            raise FoodStockError("No food items provided.")

        qty_by_item: Dict[int, int] = {}
        for entry in items:
            fid = int(entry["food_item_id"])
            qty = int(entry["quantity"])
            if qty <= 0:
                raise FoodStockError("Food quantity must be greater than zero.")
            qty_by_item[fid] = qty_by_item.get(fid, 0) + qty

        sorted_ids = sorted(qty_by_item.keys())

        with transaction.atomic():
            food_items = {
                fi.id: fi
                for fi in FoodItem.objects.select_for_update()
                .filter(id__in=sorted_ids, theatre_id=theatre_id)
                .order_by("id")
            }

            if len(food_items) != len(sorted_ids):
                raise FoodStockError(
                    "One or more food items are not available at this theatre."
                )

            total_amount = Decimal("0.00")
            for fid in sorted_ids:
                fi = food_items[fid]
                qty = qty_by_item[fid]
                if not fi.is_available:
                    raise FoodStockError(f"{fi.name} is currently unavailable.")
                if fi.stock_qty < qty:
                    raise FoodStockError(
                        f"Insufficient stock for {fi.name} (available: {fi.stock_qty})."
                    )
                total_amount += fi.price * qty

            order = FoodOrder.objects.create(
                booking=booking,
                user=user,
                theatre_id=theatre_id,
                order_code=cls._generate_order_code(),
                total_amount=total_amount,
                status=initial_status,
            )

            for fid in sorted_ids:
                fi = food_items[fid]
                qty = qty_by_item[fid]
                fi.stock_qty -= qty
                fi.save(update_fields=["stock_qty"])

                FoodOrderItem.objects.create(
                    food_order=order,
                    food_item=fi,
                    quantity=qty,
                    unit_price=fi.price,
                )
                InventoryMovement.objects.create(
                    food_item=fi,
                    delta_qty=-qty,
                    movement_type=InventoryMovement.SALE,
                    reference_id=order.order_code,
                    note=f"Order {order.order_code}",
                    created_by=user,
                )

                if fi.stock_qty <= fi.low_stock_threshold:
                    from apps.notifications.services import NotificationService

                    NotificationService.notify_admins_low_stock(fi)

            return order

    @classmethod
    def restock_food_order(cls, order: FoodOrder, actor=None) -> None:
        if order.status == FoodOrder.CANCELLED:
            return
        with transaction.atomic():
            locked_order = FoodOrder.objects.select_for_update().get(id=order.id)
            if locked_order.status == FoodOrder.CANCELLED:
                return
            for item in locked_order.items.select_related("food_item").order_by("food_item_id"):
                fi = FoodItem.objects.select_for_update().get(id=item.food_item_id)
                fi.stock_qty += item.quantity
                fi.save(update_fields=["stock_qty"])
                InventoryMovement.objects.create(
                    food_item=fi,
                    delta_qty=item.quantity,
                    movement_type=InventoryMovement.CANCELLATION_RETURN,
                    reference_id=locked_order.order_code,
                    note=f"Cancelled order {locked_order.order_code}",
                    created_by=actor,
                )
            locked_order.status = FoodOrder.CANCELLED
            locked_order.save(update_fields=["status", "updated_at"])

    @classmethod
    def adjust_stock(
        cls,
        food_item: FoodItem,
        delta_qty: int,
        movement_type: str,
        actor,
        note: str = "",
    ) -> FoodItem:
        with transaction.atomic():
            fi = FoodItem.objects.select_for_update().get(id=food_item.id)
            new_qty = fi.stock_qty + delta_qty
            if new_qty < 0:
                raise FoodStockError("Stock cannot be adjusted below zero.")
            fi.stock_qty = new_qty
            fi.save(update_fields=["stock_qty"])
            InventoryMovement.objects.create(
                food_item=fi,
                delta_qty=delta_qty,
                movement_type=movement_type,
                note=note or "Admin inventory update",
                created_by=actor,
            )
            return fi
