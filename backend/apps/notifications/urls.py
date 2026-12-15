from django.urls import path

from .views import (
    AdminNotificationListBroadcastView,
    CustomerNotificationListView,
    MarkNotificationReadView,
)

urlpatterns = [
    path("", CustomerNotificationListView.as_view(), name="notification-list"),
    path("read-all/", MarkNotificationReadView.as_view(), name="notification-read-all"),
    path("<int:pk>/read/", MarkNotificationReadView.as_view(), name="notification-read-one"),
    path("admin/", AdminNotificationListBroadcastView.as_view(), name="admin-notifications"),
]
