from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.cart.services import merge_guest_cart

from . import services
from .models import Address
from .serializers import AddressSerializer, OTPRequestSerializer, OTPVerifySerializer, UserSerializer


class OTPRequestView(APIView):
    authentication_classes: list = []

    @extend_schema(request=OTPRequestSerializer, responses={200: None})
    def post(self, request):
        s = OTPRequestSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        phone = services.request_otp(s.validated_data["phone"])
        return Response({"phone": phone})


class OTPVerifyView(APIView):
    authentication_classes: list = []

    @extend_schema(request=OTPVerifySerializer, responses={200: None})
    def post(self, request):
        s = OTPVerifySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = services.verify_otp(s.validated_data["phone"], s.validated_data["code"])
        merge_guest_cart(user, request.headers.get("X-Cart-Token"))
        refresh = RefreshToken.for_user(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": UserSerializer(user).data,
        })


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    queryset = Address.objects.none()
    permission_classes = [IsAuthenticated]
    pagination_class = None
    filter_backends: list = []

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        first = not self.get_queryset().exists()
        addr = serializer.save(user=self.request.user, is_default=first or serializer.validated_data.get("is_default", False))
        self._single_default(addr)

    def perform_update(self, serializer):
        self._single_default(serializer.save())

    def _single_default(self, addr):
        if addr.is_default:
            Address.objects.filter(user=addr.user).exclude(pk=addr.pk).update(is_default=False)
