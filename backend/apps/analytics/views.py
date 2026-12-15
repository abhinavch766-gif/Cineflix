from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.db import connection
from django.db.models import Avg, Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import IsAdminRole
from apps.bookings.models import Booking, BookingSeat
from apps.food.models import FoodItem, FoodOrder, FoodOrderItem
from apps.payments.models import Payment, Refund
from apps.shows.models import Show, ShowSeat
from .models import AuditLog
from .serializers import AuditLogSerializer


class AdminAnalyticsOverviewView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        since = timezone.now() - timedelta(days=days)

        confirmed_qs = Booking.objects.filter(status=Booking.CONFIRMED)
        recent_confirmed = confirmed_qs.filter(created_at__gte=since)

        totals = confirmed_qs.aggregate(
            total_bookings=Count("id"),
            gross_revenue=Coalesce(Sum("total_amount"), Value(Decimal("0.00")), output_field=DecimalField()),
            ticket_revenue=Coalesce(Sum("ticket_subtotal"), Value(Decimal("0.00")), output_field=DecimalField()),
            food_revenue=Coalesce(Sum("food_subtotal"), Value(Decimal("0.00")), output_field=DecimalField()),
        )
        all_bookings_count = Booking.objects.count()
        cancelled_count = Booking.objects.filter(status=Booking.CANCELLED).count()

        # Overall seat occupancy across active/scheduled shows
        seat_stats = ShowSeat.objects.filter(show__status=Show.SCHEDULED).aggregate(
            total=Count("id"),
            booked=Count("id", filter=Q(status=ShowSeat.BOOKED)),
            held=Count("id", filter=Q(status=ShowSeat.HELD)),
        )
        total_seats = seat_stats["total"] or 0
        occupancy_pct = round((seat_stats["booked"] / total_seats) * 100, 1) if total_seats else 0.0

        # Payment stats
        payment_stats = list(
            Payment.objects.values("status").annotate(
                count=Count("id"),
                amount=Coalesce(Sum("amount"), Value(Decimal("0.00")), output_field=DecimalField()),
            )
        )
        payment_methods = list(
            Payment.objects.filter(status=Payment.SUCCESS)
            .values("method")
            .annotate(
                count=Count("id"),
                amount=Coalesce(Sum("amount"), Value(Decimal("0.00")), output_field=DecimalField()),
            )
        )
        total_payments = sum(p["count"] for p in payment_stats)
        success_payments = sum(p["count"] for p in payment_stats if p["status"] in (Payment.SUCCESS, Payment.REFUNDED))
        payment_success_rate = (
            round((success_payments / total_payments) * 100, 1) if total_payments else 0.0
        )

        # Refund stats
        refund_stats = Refund.objects.aggregate(
            total_refunds=Count("id"),
            processed_refunds=Count("id", filter=Q(status=Refund.PROCESSED)),
            pending_refunds=Count("id", filter=Q(status=Refund.PENDING)),
            refunded_amount=Coalesce(
                Sum("amount", filter=Q(status=Refund.PROCESSED)),
                Value(Decimal("0.00")),
                output_field=DecimalField(),
            ),
        )

        # Daily & Monthly booking trends (grouped in local timezone to avoid MySQL tzinfo table dependency)
        daily_map = defaultdict(lambda: {"bookings": 0, "revenue": 0.0, "ticket_revenue": 0.0, "food_revenue": 0.0})
        for row in recent_confirmed.values("created_at", "total_amount", "ticket_subtotal", "food_subtotal"):
            day_str = timezone.localtime(row["created_at"]).date().isoformat()
            daily_map[day_str]["bookings"] += 1
            daily_map[day_str]["revenue"] += float(row["total_amount"])
            daily_map[day_str]["ticket_revenue"] += float(row["ticket_subtotal"])
            daily_map[day_str]["food_revenue"] += float(row["food_subtotal"])

        daily_trends = [
            {"date": day_str, **vals}
            for day_str, vals in sorted(daily_map.items())
        ]

        monthly_map = defaultdict(lambda: {"bookings": 0, "revenue": 0.0})
        for row in confirmed_qs.values("created_at", "total_amount"):
            month_str = timezone.localtime(row["created_at"]).strftime("%Y-%m")
            monthly_map[month_str]["bookings"] += 1
            monthly_map[month_str]["revenue"] += float(row["total_amount"])

        monthly_trends = [
            {"month": month_str, **vals}
            for month_str, vals in sorted(monthly_map.items())
        ]

        # Theatre-wise revenue and occupancy
        theatre_performance = []
        theatre_rev_rows = (
            confirmed_qs.values(
                "show__screen__theatre_id",
                "show__screen__theatre__name",
                "show__screen__theatre__city__name",
            )
            .annotate(
                bookings=Count("id"),
                revenue=Coalesce(Sum("total_amount"), Value(Decimal("0.00")), output_field=DecimalField()),
            )
            .order_by("-revenue")[:15]
        )
        theatre_occ_map = {
            row["show__screen__theatre_id"]: row
            for row in ShowSeat.objects.values("show__screen__theatre_id").annotate(
                total=Count("id"),
                booked=Count("id", filter=Q(status=ShowSeat.BOOKED)),
            )
        }
        for row in theatre_rev_rows:
            tid = row["show__screen__theatre_id"]
            occ = theatre_occ_map.get(tid, {"total": 0, "booked": 0})
            occ_pct = round((occ["booked"] / occ["total"]) * 100, 1) if occ["total"] else 0.0
            theatre_performance.append(
                {
                    "theatre_id": tid,
                    "theatre_name": row["show__screen__theatre__name"],
                    "city": row["show__screen__theatre__city__name"],
                    "bookings": row["bookings"],
                    "revenue": float(row["revenue"]),
                    "occupancy_percent": occ_pct,
                }
            )

        # Movie-wise performance
        movie_performance = [
            {
                "movie_id": row["show__movie_id"],
                "title": row["show__movie__title"],
                "rating_avg": float(row["show__movie__rating_avg"]),
                "bookings": row["bookings"],
                "revenue": float(row["revenue"]),
                "tickets_sold": row["tickets_sold"],
            }
            for row in (
                confirmed_qs.values(
                    "show__movie_id",
                    "show__movie__title",
                    "show__movie__rating_avg",
                )
                .annotate(
                    bookings=Count("id", distinct=True),
                    tickets_sold=Count("booking_seats", filter=Q(booking_seats__status=BookingSeat.ACTIVE)),
                    revenue=Coalesce(Sum("total_amount"), Value(Decimal("0.00")), output_field=DecimalField()),
                )
                .order_by("-revenue")[:10]
            )
        ]

        # Show-wise occupancy (top 12 active shows)
        show_occupancy = [
            {
                "show_id": row["show_id"],
                "movie_title": row["show__movie__title"],
                "theatre_name": row["show__screen__theatre__name"],
                "start_time": row["show__start_time"],
                "total_seats": row["total"],
                "booked_seats": row["booked"],
                "occupancy_percent": round((row["booked"] / row["total"]) * 100, 1)
                if row["total"]
                else 0.0,
            }
            for row in (
                ShowSeat.objects.values(
                    "show_id",
                    "show__movie__title",
                    "show__screen__theatre__name",
                    "show__start_time",
                )
                .annotate(
                    total=Count("id"),
                    booked=Count("id", filter=Q(status=ShowSeat.BOOKED)),
                )
                .order_by("-booked", "show__start_time")[:12]
            )
        ]

        # Food sales & low stock
        top_food_items = [
            {
                "name": row["food_item__name"],
                "units_sold": row["units_sold"],
                "revenue": float(row["revenue"]),
            }
            for row in (
                FoodOrderItem.objects.filter(food_order__status=FoodOrder.CONFIRMED)
                .values("food_item__name")
                .annotate(
                    units_sold=Sum("quantity"),
                    revenue=Coalesce(
                        Sum("unit_price"), Value(Decimal("0.00")), output_field=DecimalField()
                    ),
                )
                .order_by("-units_sold")[:8]
            )
        ]
        low_stock_items = list(
            FoodItem.objects.filter(stock_qty__lte=15)
            .values("id", "name", "theatre__name", "stock_qty", "low_stock_threshold")
            .order_by("stock_qty")[:10]
        )

        # Customer booking trends
        customer_count = User.objects.filter(role__name=Role.CUSTOMER).count()
        top_customers = [
            {
                "email": row["user__email"],
                "full_name": row["user__full_name"],
                "bookings": row["bookings"],
                "total_spent": float(row["total_spent"]),
            }
            for row in (
                confirmed_qs.values("user__email", "user__full_name")
                .annotate(
                    bookings=Count("id"),
                    total_spent=Coalesce(Sum("total_amount"), Value(Decimal("0.00")), output_field=DecimalField()),
                )
                .order_by("-total_spent")[:8]
            )
        ]

        return Response(
            {
                "kpis": {
                    "total_confirmed_bookings": totals["total_bookings"],
                    "total_all_bookings": all_bookings_count,
                    "cancelled_bookings": cancelled_count,
                    "cancellation_rate_percent": round(
                        (cancelled_count / all_bookings_count) * 100, 1
                    )
                    if all_bookings_count
                    else 0.0,
                    "gross_revenue": float(totals["gross_revenue"]),
                    "ticket_revenue": float(totals["ticket_revenue"]),
                    "food_revenue": float(totals["food_revenue"]),
                    "occupancy_percent": occupancy_pct,
                    "payment_success_rate": payment_success_rate,
                    "total_customers": customer_count,
                    "active_shows": Show.objects.filter(status=Show.SCHEDULED).count(),
                },
                "daily_trends": daily_trends,
                "monthly_trends": monthly_trends,
                "theatre_performance": theatre_performance,
                "movie_performance": movie_performance,
                "show_occupancy": show_occupancy,
                "food_analytics": {
                    "top_items": top_food_items,
                    "low_stock_items": low_stock_items,
                },
                "payment_analytics": {
                    "by_status": [
                        {
                            "status": p["status"],
                            "count": p["count"],
                            "amount": float(p["amount"]),
                        }
                        for p in payment_stats
                    ],
                    "by_method": [
                        {
                            "method": p["method"],
                            "count": p["count"],
                            "amount": float(p["amount"]),
                        }
                        for p in payment_methods
                    ],
                },
                "refund_analytics": {
                    "total_refunds": refund_stats["total_refunds"],
                    "processed_refunds": refund_stats["processed_refunds"],
                    "pending_refunds": refund_stats["pending_refunds"],
                    "refunded_amount": float(refund_stats["refunded_amount"]),
                },
                "customer_trends": {
                    "total_customers": customer_count,
                    "top_customers": top_customers,
                },
            }
        )


class AdminAuditLogListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related("actor").all()
    filterset_fields = ["action", "entity_type"]
    search_fields = ["action", "entity_type", "entity_id", "actor__email"]


class AdminDatabaseViewsReportView(APIView):
    """Executes MySQL Views and Stored Procedures directly to demonstrate SQL reporting."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        if connection.vendor != "mysql":
            return Response({"detail": "Database views report requires MySQL backend."})

        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM vw_movie_performance ORDER BY gross_revenue DESC LIMIT 10")
            movie_cols = [col[0] for col in cursor.description]
            movie_rows = [dict(zip(movie_cols, row)) for row in cursor.fetchall()]

            cursor.execute("SELECT * FROM vw_show_occupancy_summary ORDER BY occupancy_pct DESC LIMIT 12")
            show_cols = [col[0] for col in cursor.description]
            show_rows = [dict(zip(show_cols, row)) for row in cursor.fetchall()]

        return Response(
            {
                "vw_movie_performance": movie_rows,
                "vw_show_occupancy_summary": show_rows,
            }
        )
