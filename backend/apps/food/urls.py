from django.urls import path

from .views import (
    AdminFoodCategoryListCreateView,
    AdminFoodItemDetailView,
    AdminFoodItemListCreateView,
    AdminFoodOrderListView,
    AdminFoodOrderStatusView,
    AdminFoodRestockView,
    AdminInventoryMovementListView,
    CustomerFoodOrderListCreateView,
    FoodCategoryListView,
    FoodItemListView,
)

urlpatterns = [
    path("categories/", FoodCategoryListView.as_view(), name="food-category-list"),
    path("items/", FoodItemListView.as_view(), name="food-item-list"),
    path("orders/", CustomerFoodOrderListCreateView.as_view(), name="customer-food-orders"),
    path("admin/categories/", AdminFoodCategoryListCreateView.as_view(), name="admin-food-categories"),
    path("admin/items/", AdminFoodItemListCreateView.as_view(), name="admin-food-items"),
    path("admin/items/<int:pk>/", AdminFoodItemDetailView.as_view(), name="admin-food-item-detail"),
    path("admin/items/<int:pk>/adjust-stock/", AdminFoodRestockView.as_view(), name="admin-food-adjust-stock"),
    path("admin/orders/", AdminFoodOrderListView.as_view(), name="admin-food-orders"),
    path("admin/orders/<int:pk>/status/", AdminFoodOrderStatusView.as_view(), name="admin-food-order-status"),
    path("admin/movements/", AdminInventoryMovementListView.as_view(), name="admin-inventory-movements"),
]
