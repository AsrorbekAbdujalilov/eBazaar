from decimal import Decimal

from rest_framework import serializers

from apps.catalog.models import Product
from apps.catalog.serializers import ProductSerializer

from .models import Preset, PresetItem


class PresetItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(source="product", queryset=Product.objects.all(), write_only=True)
    is_active = serializers.BooleanField(source="product.is_active", read_only=True)

    class Meta:
        model = PresetItem
        fields = ["id", "product", "product_id", "quantity", "is_active"]


class PresetSerializer(serializers.ModelSerializer):
    items = PresetItemSerializer(many=True)
    total = serializers.SerializerMethodField()

    class Meta:
        model = Preset
        fields = ["id", "name", "items", "total", "created_at"]

    def get_total(self, obj) -> int:
        t = sum((i.quantity * i.product.price for i in obj.items.all() if i.product.is_active), Decimal(0))
        return int(t.quantize(Decimal(1)))

    def _save_items(self, preset, items):
        preset.items.all().delete()
        PresetItem.objects.bulk_create([
            PresetItem(preset=preset, product=i["product"], quantity=i["quantity"]) for i in items
        ])

    def create(self, data):
        items = data.pop("items", [])
        preset = Preset.objects.create(**data)
        self._save_items(preset, items)
        return preset

    def update(self, instance, data):
        items = data.pop("items", None)
        instance.name = data.get("name", instance.name)
        instance.save()
        if items is not None:
            self._save_items(instance, items)
        return instance


class NameSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
