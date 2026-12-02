from datetime import date as date_cls

from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.exceptions import ServiceError

from . import services
from .models import DeliverySettings


class SlotSerializer(serializers.Serializer):
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    available = serializers.BooleanField()
    full = serializers.BooleanField()
    too_soon = serializers.BooleanField()


class SlotsView(APIView):
    @extend_schema(parameters=[OpenApiParameter("date", str, description="YYYY-MM-DD")], responses=SlotSerializer(many=True))
    def get(self, request):
        raw = request.query_params.get("date")
        try:
            day = date_cls.fromisoformat(raw) if raw else timezone.localdate()
        except ValueError:
            raise ServiceError("Invalid date.", "bad_date")
        return Response(SlotSerializer(services.get_slots(day), many=True).data)


class DeliveryInfoView(APIView):
    @extend_schema(responses=None)
    def get(self, request):
        c = DeliverySettings.load()
        return Response({
            "open_hour": c.open_hour, "close_hour": c.close_hour, "lead_time_hours": c.lead_time_hours,
            "days_ahead": c.days_ahead, "min_order_amount": c.min_order_amount, "delivery_fee": c.delivery_fee,
        })
