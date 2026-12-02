from django.contrib import admin

from .models import Order, OrderItem, OrderStatusLog
from . import services


class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "status", "delivery_slot_start", "collector", "courier", "created_at")
    list_filter = ("status",)
    inlines = [ItemInline]
    actions = ["cancel_selected"]

    @admin.action(description="Cancel selected orders")
    def cancel_selected(self, request, queryset):
        for o in queryset:
            try:
                services.cancel_order(o.pk, request.user)
            except Exception as e:  # noqa: BLE001
                self.message_user(request, f"#{o.pk}: {e}", level="error")


admin.site.register(OrderStatusLog)
