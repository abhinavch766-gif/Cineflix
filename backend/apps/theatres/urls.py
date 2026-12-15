from django.urls import path

from .views import (
    AdminCityDetailView,
    AdminCityListCreateView,
    AdminScreenDetailView,
    AdminScreenListCreateView,
    AdminTheatreDetailView,
    AdminTheatreListCreateView,
    CityListView,
    ScreenListView,
    TheatreDetailView,
    TheatreListView,
)

urlpatterns = [
    path("cities/", CityListView.as_view(), name="city-list"),
    path("admin/cities/", AdminCityListCreateView.as_view(), name="admin-city-list"),
    path("admin/cities/<int:pk>/", AdminCityDetailView.as_view(), name="admin-city-detail"),
    path("", TheatreListView.as_view(), name="theatre-list"),
    path("admin/", AdminTheatreListCreateView.as_view(), name="admin-theatre-list"),
    path("admin/<int:pk>/", AdminTheatreDetailView.as_view(), name="admin-theatre-detail"),
    path("admin/screens/", AdminScreenListCreateView.as_view(), name="admin-screen-list"),
    path("admin/screens/<int:pk>/", AdminScreenDetailView.as_view(), name="admin-screen-detail"),
    path("<int:theatre_id>/screens/", ScreenListView.as_view(), name="screen-list"),
    path("<int:pk>/", TheatreDetailView.as_view(), name="theatre-detail"),
]
