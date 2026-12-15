from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.db import connection
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Verify API and MySQL InnoDB database connectivity."""
    db_ok = False
    db_engine = "unknown"
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            db_ok = cursor.fetchone()[0] == 1
            db_engine = connection.vendor
    except Exception as exc:
        return Response(
            {"status": "degraded", "database": False, "error": str(exc)},
            status=503,
        )
    return Response({"status": "ok", "database": db_ok, "vendor": db_engine})


urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    # OpenAPI / Swagger
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # Modular Apps
    path("api/auth/", include("apps.accounts.urls")),
    path("api/movies/", include("apps.movies.urls")),
    path("api/theatres/", include("apps.theatres.urls")),
    path("api/shows/", include("apps.shows.urls")),
    path("api/seating/", include("apps.seating.urls")),
    path("api/pricing/", include("apps.pricing.urls")),
    path("api/bookings/", include("apps.bookings.urls")),
    path("api/payments/", include("apps.payments.urls")),
    path("api/food/", include("apps.food.urls")),
    path("api/recommendations/", include("apps.recommendations.urls")),
    path("api/reviews/", include("apps.reviews.urls")),
    path("api/notifications/", include("apps.notifications.urls")),
    path("api/analytics/", include("apps.analytics.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
