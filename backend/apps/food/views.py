from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole
from .models import FoodCategory, FoodItem, FoodOrder, InventoryMovement
from .serializers import (
    CreateFoodOrderSerializer,
    FoodCategorySerializer,
    FoodItemSerializer,
    FoodOrderSerializer,
    InventoryMovementSerializer,
)
from .services import FoodInventoryService, FoodStockError


class FoodCategoryListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = FoodCategorySerializer
    queryset = FoodCategory.objects.all()
    pagination_class = None


class FoodItemListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = FoodItemSerializer
    filterset_fields = ["theatre", "category", "is_combo", "is_veg"]
    search_fields = ["name", "description"]

    def get_queryset(self):
        return (
            FoodItem.objects.select_related("category", "theatre")
            .filter(is_available=True)
            .order_by("category__display_order", "name")
        )


class CustomerFoodOrderListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = (
            FoodOrder.objects.select_related("theatre")
            .prefetch_related("items", "items__food_item")
            .filter(user=request.user)
            .order_by("-created_at")
        )
        return Response(FoodOrderSerializer(orders, many=True).data)

    def post(self, request):
        serializer = CreateFoodOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = None
        if serializer.validated_data.get("booking_id"):
            from apps.bookings.models import Booking

            booking = get_object_or_404(
                Booking, id=serializer.validated_data["booking_id"], user=request.user
            )
        try:
            order = FoodInventoryService.create_food_order(
                user=request.user,
                theatre_id=serializer.validated_data["theatre_id"],
                items=serializer.validated_data["items"],
                booking=booking,
                initial_status=FoodOrder.CONFIRMED,
            )
        except FoodStockError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(FoodOrderSerializer(order).data, status=status.HTTP_201_CREATED)


class AdminFoodCategoryListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = FoodCategorySerializer
    queryset = FoodCategory.objects.all()
    pagination_class = None


class AdminFoodItemListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = FoodItemSerializer
    queryset = FoodItem.objects.select_related("category", "theatre").all()
    filterset_fields = ["theatre", "category", "is_combo", "is_available"]
    search_fields = ["name", "theatre__name"]


class AdminFoodItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = FoodItemSerializer
    queryset = FoodItem.objects.select_related("category", "theatre").all()


class AdminFoodRestockView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        food_item = get_object_or_404(FoodItem, id=pk)
        delta_qty = int(request.data.get("delta_qty", 0))
        movement_type = request.data.get("movement_type", InventoryMovement.RESTOCK)
        note = request.data.get("note", "")
        if delta_qty == 0:
            return Response({"detail": "delta_qty cannot be 0."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            updated = FoodInventoryService.adjust_stock(
                food_item=food_item,
                delta_qty=delta_qty,
                movement_type=movement_type,
                actor=request.user,
                note=note,
            )
        except FoodStockError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(FoodItemSerializer(updated).data)


class AdminFoodOrderListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = FoodOrderSerializer
    queryset = FoodOrder.objects.select_related("theatre").prefetch_related("items", "items__food_item").all()
    filterset_fields = ["theatre", "status"]


class AdminFoodOrderStatusView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, pk):
        order = get_object_or_404(FoodOrder, id=pk)
        new_status = request.data.get("status")
        valid_statuses = dict(FoodOrder.STATUS_CHOICES)
        if new_status not in valid_statuses:
            return Response({"detail": "Invalid status."}, status=status.HTTP_400_BAD_REQUEST)
        if new_status == FoodOrder.CANCELLED:
            FoodInventoryService.restock_food_order(order, actor=request.user)
        else:
            order.status = new_status
            order.save(update_fields=["status", "updated_at"])
        return Response(FoodOrderSerializer(order).data)


class AdminInventoryMovementListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = InventoryMovementSerializer
    queryset = InventoryMovement.objects.select_related("food_item", "food_item__theatre", "created_by").all()
    filterset_fields = ["food_item", "movement_type"]
