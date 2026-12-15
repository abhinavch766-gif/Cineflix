from django.urls import path

from .views import (
    AdminCustomerDetailView,
    AdminCustomerListView,
    ChangePasswordView,
    LoginView,
    LogoutView,
    MeView,
    RefreshView,
    RegisterView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("admin/customers/", AdminCustomerListView.as_view(), name="admin-customers-list"),
    path("admin/customers/<uuid:id>/", AdminCustomerDetailView.as_view(), name="admin-customers-detail"),
]
