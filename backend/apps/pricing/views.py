from decimal import Decimal

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from apps.shows.models import Show
from .models import PricingRule, ShowPricing
from .serializers import PricingRuleSerializer, ShowPricingSerializer
from .services import DynamicPricingEngine


class ShowPricingPreviewView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, show_id):
        show = get_object_or_404(Show.objects.select_related("screen", "screen__theatre"), id=show_id)
        pricing_map = DynamicPricingEngine.compute_show_category_prices(show, persist=True)
        return Response(list(pricing_map.values()))


class AdminPricingRuleListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    queryset = PricingRule.objects.select_related("theatre", "category").all()
    serializer_class = PricingRuleSerializer
    filterset_fields = ["rule_type", "is_active", "theatre"]


class AdminPricingRuleDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    queryset = PricingRule.objects.all()
    serializer_class = PricingRuleSerializer


class AdminShowPricingOverrideView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, show_id):
        show = get_object_or_404(Show, id=show_id)
        category_id = request.data.get("category_id")
        override_price = request.data.get("manual_override_price")

        if not category_id:
            return Response({"detail": "category_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        sp, _ = ShowPricing.objects.get_or_create(
            show=show,
            category_id=category_id,
            defaults={"base_price": show.base_price, "computed_price": show.base_price},
        )
        sp.manual_override_price = (
            Decimal(str(override_price)) if override_price not in (None, "") else None
        )
        sp.save(update_fields=["manual_override_price", "updated_at"])
        DynamicPricingEngine.refresh_show_seat_prices(show)

        from apps.analytics.services import log_admin_action

        log_admin_action(
            actor=request.user,
            action="PRICING_OVERRIDE_SET",
            entity_type="ShowPricing",
            entity_id=str(sp.id),
            after_state={
                "show_id": show.id,
                "category_id": category_id,
                "manual_override_price": str(sp.manual_override_price),
            },
            request=request,
        )
        return Response(ShowPricingSerializer(sp).data)
