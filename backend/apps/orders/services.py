"""All order business logic. Views stay thin; every status change goes through `change_status`."""
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from datetime import timedelta

from django.utils import timezone
from django.utils.translation import gettext as _

from apps.cart.services import cart_total
from apps.common.exceptions import Conflict, PermissionDenied, ServiceError
from apps.delivery import services as delivery
from apps.delivery.models import DeliverySettings
from apps.realtime import broadcast

from .models import Order, OrderItem, OrderStatusLog

S = Order.Status

# (from, to) -> roles allowed
TRANSITIONS = {
    (S.PENDING, S.COLLECTING): {"collector", "admin"},
    (S.COLLECTING, S.READY): {"collector", "admin"},
    (S.READY, S.DELIVERING): {"courier", "admin"},
    (S.DELIVERING, S.DELIVERED): {"courier", "admin"},
    (S.PENDING, S.CANCELLED): {"customer", "admin"},
    (S.COLLECTING, S.CANCELLED): {"admin"},
    (S.READY, S.CANCELLED): {"admin"},
    (S.DELIVERING, S.CANCELLED): {"admin"},
}


def order_snapshot(order: Order) -> dict:
    return {
        "id": order.pk,
        "status": order.status,
        "total": order.total,
        "items": [
            {"id": i.pk, "status": i.status, "line_total": i.line_total}
            for i in order.items.all()
        ],
    }


def _notify(order: Order, event: str):
    data = order_snapshot(order)
    broadcast.send_after_commit(broadcast.order_group(order.pk), event, data)
    broadcast.send_after_commit(broadcast.QUEUE_GROUP, "queue_changed", {"order_id": order.pk, "status": order.status})


def change_status(order_id: int, to_status: str, actor, *, assign: bool = False) -> Order:
    """The single place where an order changes state.

    Locks the row, verifies role + current state, optionally assigns the actor as
    collector/courier (claim), writes OrderStatusLog and sends the WebSocket event.
    """
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order_id)
        key = (order.status, to_status)
        allowed = TRANSITIONS.get(key)
        if allowed is None:
            raise Conflict(_("This action is not possible in the current order status."), "bad_transition")
        if actor.role not in allowed:
            raise PermissionDenied(_("You do not have permission for this action."))
        if actor.role == "customer" and order.customer_id != actor.pk:
            raise PermissionDenied(_("You do not have permission for this action."))
        if actor.role in ("collector", "courier") and not assign:
            # non-claim transitions must be done by the assigned worker
            owner = order.collector_id if actor.role == "collector" else order.courier_id
            if owner != actor.pk:
                raise PermissionDenied(_("This order is assigned to another worker."))
        if assign:
            if to_status == S.COLLECTING:
                order.collector = actor
            elif to_status == S.DELIVERING:
                order.courier = actor
        from_status = order.status
        order.status = to_status
        order.save()
        OrderStatusLog.objects.create(order=order, from_status=from_status, to_status=to_status, actor=actor)
        _notify(order, "status_changed")
    return order


def claim_collect(order_id, actor):
    return change_status(order_id, S.COLLECTING, actor, assign=True)


def mark_ready(order_id, actor):
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order_id)
        if order.status == S.COLLECTING and order.items.filter(status=OrderItem.Status.TODO).exists():
            raise ServiceError(_("Mark every item as collected or unavailable first."), "items_pending")
        if order.status == S.COLLECTING and not order.items.exclude(status=OrderItem.Status.UNAVAILABLE).exists():
            raise ServiceError(_("All items are unavailable. Ask the admin to cancel the order."), "all_unavailable")
        return change_status(order_id, S.READY, actor)


def claim_deliver(order_id, actor):
    return change_status(order_id, S.DELIVERING, actor, assign=True)


def mark_delivered(order_id, actor):
    return change_status(order_id, S.DELIVERED, actor)


def cancel_order(order_id, actor):
    return change_status(order_id, S.CANCELLED, actor)


def set_item_status(item_id: int, new_status: str, actor) -> OrderItem:
    if new_status not in OrderItem.Status.values:
        raise ServiceError(_("Invalid item status."), "bad_item_status")
    with transaction.atomic():
        item = OrderItem.objects.select_related("order").get(pk=item_id)
        order = Order.objects.select_for_update().get(pk=item.order_id)
        if order.status != S.COLLECTING:
            raise Conflict(_("This action is not possible in the current order status."), "bad_transition")
        if actor.role != "admin" and order.collector_id != actor.pk:
            raise PermissionDenied(_("This order is assigned to another worker."))
        item.status = new_status
        item.save(update_fields=["status"])
        order = Order.objects.get(pk=order.pk)
        broadcast.send_after_commit(
            broadcast.order_group(order.pk), "item_updated",
            {**order_snapshot(order), "item_id": item.pk},
        )
    return item


@transaction.atomic
def create_order(user, cart, *, address, slot_start, payment_method, comment="") -> Order:
    items = list(cart.items.select_related("product"))
    if not items:
        raise ServiceError(_("Your cart is empty."), "empty_cart")
    active = [i for i in items if i.product.is_active]
    if len(active) != len(items):
        raise ServiceError(_("Some products in your cart are no longer available. Please review your cart."), "inactive_products")
    cfg = DeliverySettings.load()
    # lock the singleton so concurrent checkouts serialize capacity checks
    DeliverySettings.objects.select_for_update().get(pk=cfg.pk)
    total = cart_total(cart)
    min_amount = cfg.min_order_amount
    if total < min_amount:
        raise ServiceError(
            _("Minimum order amount is %(amount)s UZS.") % {"amount": f"{min_amount:,}".replace(",", " ")},
            "min_amount",
        )
    local_start = delivery.validate_slot(slot_start)
    order = Order.objects.create(
        customer=user,
        bazaar=items[0].product.bazaar,
        address_text=address.one_line(),
        address_lat=address.lat,
        address_lng=address.lng,
        contact_phone=user.phone,
        comment=comment,
        delivery_slot_start=local_start,
        delivery_slot_end=local_start + timedelta(hours=1),
        payment_method=payment_method,
        delivery_fee=cfg.delivery_fee,
    )
    OrderItem.objects.bulk_create([
        OrderItem(
            order=order, product=i.product,
            name_uz=i.product.name_uz or i.product.name, name_ru=i.product.name_ru or "", name_en=i.product.name_en or "",
            emoji=i.product.emoji, unit=i.product.unit, unit_price=i.product.price, quantity=i.quantity,
        )
        for i in items
    ])
    OrderStatusLog.objects.create(order=order, from_status="", to_status=S.PENDING, actor=user)
    cart.items.all().delete()
    _notify(order, "order_created")
    return order
