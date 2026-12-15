from django.contrib import admin
from .models import FoodCategory, FoodItem, FoodOrder, FoodOrderItem, InventoryMovement

admin.site.register(FoodCategory)
admin.site.register(FoodItem)
admin.site.register(FoodOrder)
admin.site.register(FoodOrderItem)
admin.site.register(InventoryMovement)
