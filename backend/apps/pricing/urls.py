from django.urls import path

from .views import (
    AdminPricingRuleDetailView,
    AdminPricingRuleListCreateView,
    AdminShowPricingOverrideView,
    ShowPricingPreviewView,
)

urlpatterns = [
    path("shows/<int:show_id>/", ShowPricingPreviewView.as_view(), name="show-pricing-preview"),
    path("admin/rules/", AdminPricingRuleListCreateView.as_view(), name="admin-pricing-rule-list"),
    path("admin/rules/<int:pk>/", AdminPricingRuleDetailView.as_view(), name="admin-pricing-rule-detail"),
    path(
        "admin/shows/<int:show_id>/override/",
        AdminShowPricingOverrideView.as_view(),
        name="admin-show-pricing-override",
    ),
]
