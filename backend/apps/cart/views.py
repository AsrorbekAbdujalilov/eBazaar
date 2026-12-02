from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import CartItem
from .serializers import AddItemSerializer, CartSerializer, QuantitySerializer


class CartView(APIView):
    @extend_schema(responses=CartSerializer)
    def get(self, request):
        return Response(CartSerializer(services.get_cart(request)).data)

    @extend_schema(responses=CartSerializer)
    def delete(self, request):
        services.get_cart(request).items.all().delete()
        return Response(CartSerializer(services.get_cart(request)).data)


class CartItemsView(APIView):
    @extend_schema(request=AddItemSerializer, responses=CartSerializer)
    def post(self, request):
        s = AddItemSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        cart = services.get_cart(request)
        services.add_item(cart, s.validated_data["product"], s.validated_data["quantity"])
        return Response(CartSerializer(cart).data, status=status.HTTP_201_CREATED)


class CartItemDetailView(APIView):
    def _item(self, request, pk):
        cart = services.get_cart(request)
        return cart, get_object_or_404(CartItem.objects.select_related("product"), pk=pk, cart=cart)

    @extend_schema(request=QuantitySerializer, responses=CartSerializer)
    def patch(self, request, pk):
        cart, item = self._item(request, pk)
        s = QuantitySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        services.set_quantity(item, s.validated_data["quantity"])
        return Response(CartSerializer(cart).data)

    @extend_schema(responses=CartSerializer)
    def delete(self, request, pk):
        cart, item = self._item(request, pk)
        item.delete()
        return Response(CartSerializer(cart).data)
