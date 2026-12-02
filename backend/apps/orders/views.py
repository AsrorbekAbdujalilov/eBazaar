from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart import services as cart_services
from apps.common.permissions import IsCollector, IsCourier, IsCustomer, IsWorker

from . import services
from .models import Order, OrderItem
from .serializers import (CreateOrderSerializer, ItemStatusSerializer, OrderListSerializer, OrderSerializer,
                          WorkerOrderSerializer)

S = Order.Status


def _qs():
    return Order.objects.select_related("customer", "collector", "courier").prefetch_related("items", "status_logs")


# ---------- customer ----------
class OrderListCreateView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(responses=OrderListSerializer(many=True))
    def get(self, request):
        qs = _qs().filter(customer=request.user)
        return Response(OrderListSerializer(qs, many=True).data)

    @extend_schema(request=CreateOrderSerializer, responses=OrderSerializer)
    def post(self, request):
        s = CreateOrderSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        cart = cart_services.get_cart(request)
        order = services.create_order(request.user, cart, **s.validated_data)
        return Response(OrderSerializer(_qs().get(pk=order.pk)).data, status=status.HTTP_201_CREATED)


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=OrderSerializer)
    def get(self, request, pk):
        order = get_object_or_404(_qs(), pk=pk)
        u = request.user
        if u.role == "customer":
            if order.customer_id != u.pk:
                return Response(status=404)
            return Response(OrderSerializer(order).data)
        return Response(WorkerOrderSerializer(order).data)


class OrderCancelView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(request=None, responses=OrderSerializer)
    def post(self, request, pk):
        services.cancel_order(pk, request.user)
        return Response(OrderSerializer(_qs().get(pk=pk)).data)


# ---------- workers ----------
class _WorkerAction(APIView):
    permission_classes: list = []
    service = None

    @extend_schema(request=None, responses=WorkerOrderSerializer)
    def post(self, request, pk):
        self.service(pk, request.user)
        return Response(WorkerOrderSerializer(_qs().get(pk=pk)).data)


class CollectQueueView(APIView):
    permission_classes = [IsCollector]

    @extend_schema(responses=WorkerOrderSerializer(many=True))
    def get(self, request):
        qs = _qs().filter(status=S.PENDING).order_by("delivery_slot_start")
        return Response(WorkerOrderSerializer(qs, many=True).data)


class CollectMineView(APIView):
    permission_classes = [IsCollector]

    @extend_schema(responses=WorkerOrderSerializer(many=True))
    def get(self, request):
        qs = _qs().filter(collector=request.user, status=S.COLLECTING).order_by("delivery_slot_start")
        return Response(WorkerOrderSerializer(qs, many=True).data)


class ClaimCollectView(_WorkerAction):
    permission_classes = [IsCollector]
    service = staticmethod(services.claim_collect)


class OrderItemView(APIView):
    permission_classes = [IsCollector]

    @extend_schema(request=ItemStatusSerializer, responses=WorkerOrderSerializer)
    def patch(self, request, pk):
        s = ItemStatusSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        item = services.set_item_status(pk, s.validated_data["status"], request.user)
        return Response(WorkerOrderSerializer(_qs().get(pk=item.order_id)).data)


class ReadyView(_WorkerAction):
    permission_classes = [IsCollector]
    service = staticmethod(services.mark_ready)


class DeliverQueueView(APIView):
    permission_classes = [IsCourier]

    @extend_schema(responses=WorkerOrderSerializer(many=True))
    def get(self, request):
        qs = _qs().filter(status=S.READY).order_by("delivery_slot_start")
        return Response(WorkerOrderSerializer(qs, many=True).data)


class DeliverMineView(APIView):
    permission_classes = [IsCourier]

    @extend_schema(responses=WorkerOrderSerializer(many=True))
    def get(self, request):
        qs = _qs().filter(courier=request.user, status=S.DELIVERING).order_by("delivery_slot_start")
        return Response(WorkerOrderSerializer(qs, many=True).data)


class ClaimDeliverView(_WorkerAction):
    permission_classes = [IsCourier]
    service = staticmethod(services.claim_deliver)


class DeliveredView(_WorkerAction):
    permission_classes = [IsCourier]
    service = staticmethod(services.mark_delivered)
