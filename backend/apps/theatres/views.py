from rest_framework import generics
from rest_framework.permissions import AllowAny

from apps.accounts.permissions import IsAdminRole
from .models import City, Screen, Theatre
from .serializers import CitySerializer, ScreenSerializer, TheatreSerializer


class CityListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CitySerializer
    queryset = City.objects.filter(is_active=True)
    pagination_class = None


class AdminCityListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = CitySerializer
    queryset = City.objects.all()
    pagination_class = None


class AdminCityDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = CitySerializer
    queryset = City.objects.all()


class TheatreListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TheatreSerializer
    search_fields = ["name", "address", "city__name"]
    filterset_fields = ["city", "screens__screen_type"]

    def get_queryset(self):
        return (
            Theatre.objects.select_related("city")
            .prefetch_related("screens")
            .filter(is_active=True)
            .distinct()
        )


class TheatreDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = TheatreSerializer
    queryset = Theatre.objects.select_related("city").prefetch_related("screens").filter(is_active=True)


class AdminTheatreListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = TheatreSerializer
    queryset = Theatre.objects.select_related("city").prefetch_related("screens").all()
    search_fields = ["name", "city__name", "address"]
    filterset_fields = ["city", "is_active"]

    def perform_create(self, serializer):
        theatre = serializer.save()
        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=self.request.user,
            action="THEATRE_CREATED",
            entity_type="Theatre",
            entity_id=str(theatre.id),
            after_state={"name": theatre.name, "city": theatre.city.name},
            request=self.request,
        )


class AdminTheatreDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = TheatreSerializer
    queryset = Theatre.objects.select_related("city").prefetch_related("screens").all()


class ScreenListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = ScreenSerializer
    pagination_class = None

    def get_queryset(self):
        return Screen.objects.select_related("theatre").filter(
            theatre_id=self.kwargs["theatre_id"], is_active=True
        )


class AdminScreenListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = ScreenSerializer
    queryset = Screen.objects.select_related("theatre").all()
    filterset_fields = ["theatre", "screen_type", "is_active"]

    def perform_create(self, serializer):
        screen = serializer.save()
        # Auto-generate default auditorium seat map on screen creation
        from apps.seating.services import generate_screen_layout

        generate_screen_layout(screen)


class AdminScreenDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = ScreenSerializer
    queryset = Screen.objects.select_related("theatre").all()
