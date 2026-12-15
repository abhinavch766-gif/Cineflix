from django.urls import path

from .views import (
    AdminPaymentListView,
    AdminRefundActionView,
    AdminRefundListView,
    CustomerPaymentListView,
    CustomerRefundListView,
    SimulatedCheckoutView,
)

urlpatterns = [
    path("checkout/", SimulatedCheckoutView.as_view(), name="payment-checkout"),
    path("my-transactions/", CustomerPaymentListView.as_view(), name="my-payments"),
    path("my-refunds/", CustomerRefundListView.as_view(), name="my-refunds"),
    path("admin/transactions/", AdminPaymentListView.as_view(), name="admin-payments"),
    path("admin/refunds/", AdminRefundListView.as_view(), name="admin-refunds"),
    path("admin/refunds/<int:pk>/action/", AdminRefundActionView.as_view(), name="admin-refund-action"),
]
