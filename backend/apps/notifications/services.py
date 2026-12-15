from django.core.mail import send_mail
from django.conf import settings

from apps.accounts.models import Role, User
from .models import Notification, NotificationLog


class NotificationService:
    """Dispatches in-app, console-email, and simulated SMS notifications."""

    @classmethod
    def dispatch(
        cls,
        user,
        title: str,
        message: str,
        metadata: dict = None,
        send_email: bool = True,
        send_sms: bool = False,
    ) -> Notification:
        in_app = Notification.objects.create(
            user=user,
            channel=Notification.IN_APP,
            title=title[:200],
            message=message,
            metadata=metadata or {},
        )
        NotificationLog.objects.create(
            notification=in_app,
            recipient=user.email,
            channel=Notification.IN_APP,
            status=NotificationLog.SENT,
            provider_response="Delivered to in-app inbox",
        )

        if send_email and user.email:
            try:
                send_mail(
                    subject=f"[CINEFLIX] {title}",
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
                NotificationLog.objects.create(
                    notification=in_app,
                    recipient=user.email,
                    channel=Notification.EMAIL,
                    status=NotificationLog.SIMULATED,
                    provider_response="Email dispatched via Django console backend",
                )
            except Exception as exc:
                NotificationLog.objects.create(
                    notification=in_app,
                    recipient=user.email,
                    channel=Notification.EMAIL,
                    status=NotificationLog.FAILED,
                    provider_response=str(exc)[:250],
                )

        if send_sms:
            phone = getattr(getattr(user, "profile", None), "phone", "") or "N/A"
            NotificationLog.objects.create(
                notification=in_app,
                recipient=phone,
                channel=Notification.SMS,
                status=NotificationLog.SIMULATED,
                provider_response=f"Simulated SMS queued to {phone}",
            )

        return in_app

    @classmethod
    def notify_booking_confirmed(cls, booking):
        cls.dispatch(
            user=booking.user,
            title=f"Booking Confirmed: {booking.show.movie.title}",
            message=(
                f"Your booking {booking.booking_code} for {booking.show.movie.title} "
                f"at {booking.show.screen.theatre.name} is confirmed! Total: INR {booking.total_amount}."
            ),
            metadata={"booking_id": booking.id, "booking_code": booking.booking_code},
            send_email=True,
            send_sms=True,
        )

    @classmethod
    def notify_payment_failed(cls, booking, reason: str):
        cls.dispatch(
            user=booking.user,
            title=f"Payment Failed for {booking.booking_code}",
            message=f"Payment could not be completed ({reason}). You can retry before your 5-minute hold expires.",
            metadata={"booking_id": booking.id, "booking_code": booking.booking_code},
            send_email=True,
            send_sms=False,
        )

    @classmethod
    def notify_booking_cancelled(cls, booking):
        cls.dispatch(
            user=booking.user,
            title=f"Booking Cancelled: {booking.booking_code}",
            message=f"Your booking {booking.booking_code} has been cancelled and any eligible refund has been initiated.",
            metadata={"booking_id": booking.id, "booking_code": booking.booking_code},
            send_email=True,
            send_sms=True,
        )

    @classmethod
    def notify_admins_low_stock(cls, food_item):
        admins = User.objects.filter(role__name=Role.ADMIN, is_active=True)
        for admin in admins:
            cls.dispatch(
                user=admin,
                title=f"Low F&B Stock Alert: {food_item.name}",
                message=(
                    f"{food_item.name} at {food_item.theatre.name} has only "
                    f"{food_item.stock_qty} units left (threshold: {food_item.low_stock_threshold})."
                ),
                metadata={"food_item_id": food_item.id, "theatre_id": food_item.theatre_id},
                send_email=False,
                send_sms=False,
            )
