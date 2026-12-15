from django.urls import path

from .views import (
    AdminAnalyticsOverviewView,
    AdminAuditLogListView,
    AdminDatabaseViewsReportView,
)

urlpatterns = [
    path("admin/overview/", AdminAnalyticsOverviewView.as_view(), name="admin-analytics-overview"),
    path("admin/audit-logs/", AdminAuditLogListView.as_view(), name="admin-audit-logs"),
    path("admin/db-views/", AdminDatabaseViewsReportView.as_view(), name="admin-db-views"),
]
