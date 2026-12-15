from django.urls import path

from .views import (
    AdminRegenerateScreenSeatsView,
    AdminSeatCategoryDetailView,
    CreateSeatHoldView,
    SeatCategoryListView,
    SeatHoldDetailView,
)

urlpatterns = [
    path("categories/", SeatCategoryListView.as_view(), name="seat-category-list"),
    path("admin/categories/<int:pk>/", AdminSeatCategoryDetailView.as_view(), name="admin-seat-category-detail"),
    path("admin/screens/<int:screen_id>/regenerate/", AdminRegenerateScreenSeatsView.as_view(), name="admin-regenerate-seats"),
    path("holds/", CreateSeatHoldView.as_view(), name="seat-hold-create"),
    path("holds/<uuid:hold_token>/", SeatHoldDetailView.as_view(), name="seat-hold-detail"),
]
