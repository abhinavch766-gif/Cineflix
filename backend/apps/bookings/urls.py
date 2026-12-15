from django.urls import path

from .views import (
    AdminBookingListView,
    AdminVerifyQRView,
    BookingPDFView,
    BookingQRView,
    CancelBookingView,
    CustomerBookingDetailView,
    CustomerBookingListCreateView,
)

urlpatterns = [
    path("", CustomerBookingListCreateView.as_view(), name="booking-list-create"),
    path("verify-qr/", AdminVerifyQRView.as_view(), name="booking-verify-qr"),
    path("admin/", AdminBookingListView.as_view(), name="admin-booking-list"),
    path("<int:pk>/", CustomerBookingDetailView.as_view(), name="booking-detail"),
    path("<int:pk>/pdf/", BookingPDFView.as_view(), name="booking-pdf"),
    path("<int:pk>/qr/", BookingQRView.as_view(), name="booking-qr"),
    path("<int:pk>/cancel/", CancelBookingView.as_view(), name="booking-cancel"),
]
