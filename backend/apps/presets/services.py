from django.db import transaction
from django.utils.translation import gettext as _

from apps.cart import services as cart_services
from apps.common.exceptions import ServiceError

from .models import Preset, PresetItem


@transaction.atomic
def create_from_cart(user, cart, name) -> Preset:
    items = [i for i in cart.items.select_related("product") if i.product.is_active]
    if not items:
        raise ServiceError(_("Your cart is empty."), "empty_cart")
    preset = Preset.objects.create(user=user, name=name)
    PresetItem.objects.bulk_create([PresetItem(preset=preset, product=i.product, quantity=i.quantity) for i in items])
    return preset


@transaction.atomic
def create_from_order(user, order, name) -> Preset:
    if order.customer_id != user.pk:
        raise ServiceError(_("Order not found."), "not_found", status_code=404)
    preset = Preset.objects.create(user=user, name=name)
    rows = {}
    for i in order.items.select_related("product"):
        if i.product and i.product.is_active:
            rows[i.product_id] = PresetItem(preset=preset, product=i.product, quantity=i.quantity)
    if not rows:
        raise ServiceError(_("None of the products in this order are available any more."), "no_active")
    PresetItem.objects.bulk_create(rows.values())
    return preset


@transaction.atomic
def add_to_cart(preset: Preset, cart) -> dict:
    """Adds the template to the cart. Inactive products are skipped and reported."""
    added, skipped = [], []
    for pi in preset.items.select_related("product"):
        if not pi.product.is_active:
            skipped.append(pi.product.name)
            continue
        try:
            cart_services.add_item(cart, pi.product, pi.quantity)
            added.append(pi.product.name)
        except ServiceError:
            skipped.append(pi.product.name)
    return {"added": added, "skipped": skipped}
