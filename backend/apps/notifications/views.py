from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import IsAdminRole
from .models import Notification, NotificationLog
from .serializers import NotificationLogSerializer, NotificationSerializer
from .services import NotificationService


class CustomerNotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifs = Notification.objects.filter(user=request.user).order_by("-created_at")[:50]
        unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
        return Response(
            {
                "unread_count": unread_count,
                "results": NotificationSerializer(notifs, many=True).data,
            }
        )


class MarkNotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk=None):
        if pk is None:
            Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
            return Response({"detail": "All notifications marked as read."})
        notif = get_object_or_404(Notification, id=pk, user=request.user)
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notif).data)


class AdminNotificationListBroadcastView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        logs = NotificationLog.objects.select_related("notification").all()[:100]
        return Response(NotificationLogSerializer(logs, many=True).data)

    def post(self, request):
        title = request.data.get("title", "").strip()
        message = request.data.get("message", "").strip()
        send_email = bool(request.data.get("send_email", True))
        send_sms = bool(request.data.get("send_sms", False))
        user_id = request.data.get("user_id")

        if not title or not message:
            return Response(
                {"detail": "title and message are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user_id:
            targets = list(User.objects.filter(id=user_id, is_active=True))
        else:
            targets = list(User.objects.filter(role__name=Role.CUSTOMER, is_active=True))

        for u in targets:
            NotificationService.dispatch(
                user=u,
                title=title,
                message=message,
                metadata={"broadcast": True},
                send_email=send_email,
                send_sms=send_sms,
            )

        return Response(
            {"dispatched_count": len(targets)},
            status=status.HTTP_201_CREATED,
        )
