from decimal import Decimal

from django.conf import settings
from django.db import models


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COLLECTING = "collecting", "Collecting"
        READY = "ready_for_pickup", "Ready for pickup"
        DELIVERING = "delivering", "Delivering"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash on delivery"
        CARD = "card", "Card on delivery"

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    bazaar = models.ForeignKey("catalog.Bazaar", on_delete=models.PROTECT, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    collector = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="collected_orders")
    courier = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="delivered_orders")

    # address snapshot
    address_text = models.CharField(max_length=500)
    address_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    address_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    contact_phone = models.CharField(max_length=16)
    comment = models.TextField(blank=True)

    delivery_slot_start = models.DateTimeField(db_index=True)
    delivery_slot_end = models.DateTimeField()
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    delivery_fee = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk}"

    @property
    def items_total(self) -> int:
        total = Decimal(0)
        for it in self.items.all():
            if it.status != OrderItem.Status.UNAVAILABLE:
                total += it.quantity * it.unit_price
        return int(total.quantize(Decimal(1)))

    @property
    def total(self) -> int:
        return self.items_total + self.delivery_fee


class OrderItem(models.Model):
    class Status(models.TextChoices):
        TODO = "todo", "To buy"
        COLLECTED = "collected", "Collected"
        UNAVAILABLE = "unavailable", "Unavailable"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", on_delete=models.SET_NULL, null=True, blank=True)
    # snapshot (per language, so the customer and worker both see their own language)
    name_uz = models.CharField(max_length=200)
    name_ru = models.CharField(max_length=200, blank=True)
    name_en = models.CharField(max_length=200, blank=True)
    emoji = models.CharField(max_length=8, blank=True)
    unit = models.CharField(max_length=8)
    unit_price = models.PositiveIntegerField()
    quantity = models.DecimalField(max_digits=8, decimal_places=3)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.TODO)

    class Meta:
        ordering = ["id"]

    @property
    def line_total(self) -> int:
        return int((self.quantity * self.unit_price).quantize(Decimal(1)))


class OrderStatusLog(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_logs")
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
