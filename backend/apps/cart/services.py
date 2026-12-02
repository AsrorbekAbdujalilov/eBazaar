import uuid
from decimal import Decimal

from django.db import transaction
from django.utils.translation import gettext as _

from apps.catalog.models import Product
from apps.common.exceptions import ServiceError

from .models import Cart, CartItem


def _parse_token(raw):
    try:
        return uuid.UUID(str(raw))
    except (ValueError, TypeError):
        return None


def get_cart(request, create=True) -> Cart | None:
    """User's cart if authenticated, otherwise guest cart identified by X-Cart-Token."""
    if request.user.is_authenticated:
        cart, _c = Cart.objects.get_or_create(user=request.user)
        return cart
    token = _parse_token(request.headers.get("X-Cart-Token"))
    if not token:
        raise ServiceError(_("Cart token is missing."), "no_cart_token")
    if create:
        cart, _c = Cart.objects.get_or_create(token=token, user=None)
        return cart
    return Cart.objects.filter(token=token, user=None).first()


def _check_qty(product: Product, qty: Decimal):
    if not product.is_active:
        raise ServiceError(_("This product is not available."), "inactive_product")
    if not product.valid_quantity(qty):
        raise ServiceError(
            _("Invalid quantity: minimum %(min)s, step %(step)s.")
            % {"min": product.min_qty.normalize(), "step": product.step.normalize()},
            "invalid_quantity",
        )


@transaction.atomic
def add_item(cart: Cart, product: Product, qty: Decimal) -> CartItem:
    item = CartItem.objects.filter(cart=cart, product=product).first()
    new_qty = (item.quantity + qty) if item else qty
    _check_qty(product, new_qty)
    if item:
        item.quantity = new_qty
        item.save(update_fields=["quantity"])
    else:
        item = CartItem.objects.create(cart=cart, product=product, quantity=new_qty)
    cart.save()
    return item


def set_quantity(item: CartItem, qty: Decimal) -> CartItem:
    _check_qty(item.product, qty)
    item.quantity = qty
    item.save(update_fields=["quantity"])
    return item


@transaction.atomic
def merge_guest_cart(user, raw_token) -> None:
    """Guest cart merges into the user's cart: quantities add up. The guest cart is deleted."""
    token = _parse_token(raw_token)
    if not token:
        return
    guest = Cart.objects.filter(token=token, user=None).first()
    if not guest:
        return
    mine, _c = Cart.objects.get_or_create(user=user)
    for gi in guest.items.select_related("product"):
        if not gi.product.is_active:
            continue
        existing = CartItem.objects.filter(cart=mine, product=gi.product).first()
        if existing:
            existing.quantity += gi.quantity
            existing.save(update_fields=["quantity"])
        else:
            CartItem.objects.create(cart=mine, product=gi.product, quantity=gi.quantity)
    guest.delete()


def cart_total(cart: Cart) -> int:
    total = Decimal(0)
    for it in cart.items.select_related("product"):
        if it.product.is_active:
            total += it.quantity * it.product.price
    return int(total.quantize(Decimal(1)))
