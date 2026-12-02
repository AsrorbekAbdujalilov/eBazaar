from django.utils import translation
from rest_framework import serializers

from apps.accounts.models import Address

from .models import Order, OrderItem, OrderStatusLog


class OrderItemSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    line_total = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "name", "emoji", "unit", "unit_price", "quantity", "status", "line_total"]

    def get_name(self, obj) -> str:
        lang = translation.get_language() or "uz"
        return getattr(obj, f"name_{lang[:2]}", "") or obj.name_uz


class StatusLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderStatusLog
        fields = ["from_status", "to_status", "created_at"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    items_total = serializers.IntegerField(read_only=True)
    total = serializers.IntegerField(read_only=True)
    logs = StatusLogSerializer(source="status_logs", many=True, read_only=True)
    collector_name = serializers.CharField(source="collector.name", read_only=True, default="")
    courier_name = serializers.CharField(source="courier.name", read_only=True, default="")
    courier_phone = serializers.CharField(source="courier.phone", read_only=True, default="")

    class Meta:
        model = Order
        fields = ["id", "status", "address_text", "address_lat", "address_lng", "contact_phone", "comment",
                  "delivery_slot_start", "delivery_slot_end", "payment_method", "delivery_fee",
                  "items_total", "total", "items", "logs", "created_at",
                  "collector_name", "courier_name", "courier_phone"]


class OrderListSerializer(serializers.ModelSerializer):
    items_count = serializers.IntegerField(source="items.count", read_only=True)
    total = serializers.IntegerField(read_only=True)

    class Meta:
        model = Order
        fields = ["id", "status", "delivery_slot_start", "delivery_slot_end", "total", "items_count", "created_at"]


class WorkerOrderSerializer(OrderSerializer):
    """Workers also see customer name/phone."""

    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)

    class Meta(OrderSerializer.Meta):
        fields = OrderSerializer.Meta.fields + ["customer_name", "customer_phone"]


class CreateOrderSerializer(serializers.Serializer):
    address = serializers.PrimaryKeyRelatedField(queryset=Address.objects.all())
    slot_start = serializers.DateTimeField()
    payment_method = serializers.ChoiceField(choices=Order.PaymentMethod.choices, default=Order.PaymentMethod.CASH)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def validate_address(self, value):
        if value.user_id != self.context["request"].user.pk:
            raise serializers.ValidationError("Invalid address.")
        return value


class ItemStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=OrderItem.Status.choices)
