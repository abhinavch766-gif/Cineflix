from datetime import datetime, timedelta

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from apps.pricing.services import DynamicPricingEngine
from apps.seating.models import Seat, SeatHold
from apps.seating.serializers import SeatHoldSerializer
from apps.seating.services import SeatReservationEngine
from .models import Show, ShowSeat
from .serializers import (
    AdminShowCreateUpdateSerializer,
    ShowListSerializer,
    ShowSeatSerializer,
)


class ShowListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ShowListSerializer
    pagination_class = None

    def get_queryset(self):
        SeatReservationEngine.release_expired_holds()
        qs = (
            Show.objects.select_related(
                "movie", "screen", "screen__theatre", "screen__theatre__city"
            )
            .filter(status=Show.SCHEDULED)
            .annotate(
                total_seats=Count("show_seats"),
                available_seats=Count(
                    "show_seats", filter=Q(show_seats__status=ShowSeat.AVAILABLE)
                ),
            )
        )
        params = self.request.query_params
        if params.get("include_past") not in ("true", "1"):
            qs = qs.filter(start_time__gte=timezone.now())

        if params.get("movie"):
            qs = qs.filter(movie_id=params["movie"])
        if params.get("city"):
            qs = qs.filter(screen__theatre__city_id=params["city"])
        if params.get("theatre"):
            qs = qs.filter(screen__theatre_id=params["theatre"])
        if params.get("format"):
            qs = qs.filter(format__iexact=params["format"])
        if params.get("language"):
            qs = qs.filter(language__iexact=params["language"])
        if params.get("date"):
            try:
                target_date = datetime.strptime(params["date"], "%Y-%m-%d").date()
                day_start = timezone.make_aware(
                    datetime.combine(target_date, datetime.min.time())
                )
                day_end = day_start + timedelta(days=1)
                qs = qs.filter(start_time__gte=day_start, start_time__lt=day_end)
            except ValueError:
                pass
        return qs.order_by("start_time")


class ShowDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = ShowListSerializer

    def get_queryset(self):
        return Show.objects.select_related(
            "movie", "screen", "screen__theatre", "screen__theatre__city"
        ).annotate(
            total_seats=Count("show_seats"),
            available_seats=Count(
                "show_seats", filter=Q(show_seats__status=ShowSeat.AVAILABLE)
            ),
        )


class ShowSeatsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        show = get_object_or_404(
            Show.objects.select_related(
                "movie", "screen", "screen__theatre", "screen__theatre__city"
            ),
            id=pk,
        )
        # Clean expired holds first so availability is always accurate
        SeatReservationEngine.release_expired_holds(show_id=show.id)
        pricing_map = DynamicPricingEngine.refresh_show_seat_prices(show)

        show_seats = (
            ShowSeat.objects.select_related("seat", "seat__category")
            .filter(show=show)
            .order_by("seat__grid_row", "seat__grid_col")
        )
        aisle_gaps = list(
            Seat.objects.filter(screen=show.screen, is_aisle_gap=True).values(
                "row_label", "grid_row", "grid_col"
            )
        )

        my_active_hold = None
        if request.user and request.user.is_authenticated:
            hold = (
                SeatHold.objects.filter(
                    show=show,
                    user=request.user,
                    status=SeatHold.ACTIVE,
                    expires_at__gt=timezone.now(),
                )
                .order_by("-created_at")
                .first()
            )
            if hold:
                my_active_hold = SeatHoldSerializer(hold).data

        return Response(
            {
                "show": {
                    "id": show.id,
                    "movie_id": show.movie_id,
                    "movie_title": show.movie.title,
                    "movie_poster": show.movie.poster_url,
                    "theatre_id": show.screen.theatre_id,
                    "theatre_name": show.screen.theatre.name,
                    "city_name": show.screen.theatre.city.name,
                    "screen_id": show.screen_id,
                    "screen_name": show.screen.name,
                    "screen_type": show.screen.screen_type,
                    "total_rows": show.screen.total_rows,
                    "total_cols": show.screen.total_cols,
                    "start_time": show.start_time,
                    "language": show.language,
                    "format": show.format,
                    "base_price": str(show.base_price),
                },
                "pricing": [
                    {
                        "category_id": cid,
                        "category_name": info["category_name"],
                        "display_name": info["display_name"],
                        "color_hex": info["color_hex"],
                        "final_price": str(info["final_price"]),
                        "is_override": info["is_override"],
                        "breakdown": info["breakdown"],
                    }
                    for cid, info in pricing_map.items()
                ],
                "seats": ShowSeatSerializer(
                    show_seats, many=True, context={"request": request}
                ).data,
                "aisle_gaps": aisle_gaps,
                "my_active_hold": my_active_hold,
            }
        )


class AdminShowListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    queryset = Show.objects.select_related(
        "movie", "screen", "screen__theatre", "screen__theatre__city"
    ).all()
    filterset_fields = ["movie", "screen", "status", "format"]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return AdminShowCreateUpdateSerializer
        return ShowListSerializer

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .annotate(
                total_seats=Count("show_seats"),
                available_seats=Count(
                    "show_seats", filter=Q(show_seats__status=ShowSeat.AVAILABLE)
                ),
            )
            .order_by("-start_time")
        )

    def perform_create(self, serializer):
        show = serializer.save()
        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=self.request.user,
            action="SHOW_CREATED",
            entity_type="Show",
            entity_id=str(show.id),
            after_state={"movie": show.movie.title, "start_time": show.start_time.isoformat()},
            request=self.request,
        )


class AdminShowDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    queryset = Show.objects.all()
    serializer_class = AdminShowCreateUpdateSerializer


class AdminToggleShowSeatBlockView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, show_id, show_seat_id):
        ss = get_object_or_404(ShowSeat, id=show_seat_id, show_id=show_id)
        if ss.status == ShowSeat.BOOKED:
            return Response(
                {"detail": "Cannot block an already booked seat."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ss.status = ShowSeat.AVAILABLE if ss.status == ShowSeat.BLOCKED else ShowSeat.BLOCKED
        ss.locked_by = None
        ss.hold_expires_at = None
        ss.save(update_fields=["status", "locked_by", "hold_expires_at"])
        return Response({"id": ss.id, "status": ss.status})
