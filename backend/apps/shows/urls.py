from django.urls import path

from .views import (
    AdminShowDetailView,
    AdminShowListCreateView,
    AdminToggleShowSeatBlockView,
    ShowDetailView,
    ShowListView,
    ShowSeatsView,
)

urlpatterns = [
    path("", ShowListView.as_view(), name="show-list"),
    path("admin/", AdminShowListCreateView.as_view(), name="admin-show-list"),
    path("admin/<int:pk>/", AdminShowDetailView.as_view(), name="admin-show-detail"),
    path(
        "admin/<int:show_id>/seats/<int:show_seat_id>/toggle-block/",
        AdminToggleShowSeatBlockView.as_view(),
        name="admin-toggle-seat-block",
    ),
    path("<int:pk>/", ShowDetailView.as_view(), name="show-detail"),
    path("<int:pk>/seats/", ShowSeatsView.as_view(), name="show-seats"),
]
