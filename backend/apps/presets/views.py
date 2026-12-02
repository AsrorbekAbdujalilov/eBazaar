from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.cart import services as cart_services
from apps.cart.serializers import CartSerializer
from apps.orders.models import Order

from . import services
from .models import Preset
from .serializers import NameSerializer, PresetSerializer


class PresetViewSet(viewsets.ModelViewSet):
    serializer_class = PresetSerializer
    queryset = Preset.objects.none()
    permission_classes = [IsAuthenticated]
    pagination_class = None
    filter_backends: list = []

    def get_queryset(self):
        return Preset.objects.filter(user=self.request.user).prefetch_related("items__product")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @extend_schema(request=NameSerializer, responses=PresetSerializer)
    @action(detail=False, methods=["post"], url_path="from-cart")
    def from_cart(self, request):
        s = NameSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        preset = services.create_from_cart(request.user, cart_services.get_cart(request), s.validated_data["name"])
        return Response(PresetSerializer(preset).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=NameSerializer, responses=PresetSerializer)
    @action(detail=False, methods=["post"], url_path=r"from-order/(?P<order_id>\d+)")
    def from_order(self, request, order_id):
        s = NameSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        order = get_object_or_404(Order, pk=order_id)
        preset = services.create_from_order(request.user, order, s.validated_data["name"])
        return Response(PresetSerializer(preset).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=None, responses=None)
    @action(detail=True, methods=["post"], url_path="to-cart")
    def to_cart(self, request, pk=None):
        preset = self.get_object()
        cart = cart_services.get_cart(request)
        result = services.add_to_cart(preset, cart)
        return Response({**result, "cart": CartSerializer(cart).data})
