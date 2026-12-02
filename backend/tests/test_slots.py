from datetime import timedelta

import pytest
from django.utils import timezone

from apps.common.exceptions import ServiceError
from apps.delivery import services
from apps.delivery.models import DeliverySettings

from .conftest import future_slot


def test_slot_under_two_hours_rejected():
    t = (timezone.localtime() + timedelta(minutes=30)).replace(minute=0, second=0, microsecond=0)
    with pytest.raises(ServiceError) as e:
        services.validate_slot(t)
    assert e.value.get_codes() == "too_soon"


def test_slot_outside_working_hours():
    DeliverySettings.objects.filter(pk=1).update(open_hour=9, close_hour=21)
    t = (timezone.localtime() + timedelta(days=1)).replace(hour=3, minute=0, second=0, microsecond=0)
    with pytest.raises(ServiceError) as e:
        services.validate_slot(t)
    assert e.value.get_codes() == "outside_hours"


def test_valid_slot_ok():
    assert services.validate_slot(future_slot(6))


def test_full_slot(customer, products, address):
    from decimal import Decimal

    from apps.cart.models import Cart, CartItem
    from apps.orders import services as osv

    slot = future_slot(6)
    for _i in range(2):  # capacity = 2
        cart = Cart.objects.create(user=customer) if not hasattr(customer, "cart") else customer.cart
        CartItem.objects.update_or_create(cart=cart, product=products[0], defaults={"quantity": Decimal("2")})
        osv.create_order(customer, cart, address=address, slot_start=slot, payment_method="cash")
    cart = customer.cart
    CartItem.objects.update_or_create(cart=cart, product=products[0], defaults={"quantity": Decimal("2")})
    with pytest.raises(ServiceError) as e:
        osv.create_order(customer, cart, address=address, slot_start=slot, payment_method="cash")
    assert e.value.get_codes() == "slot_full"
    slots = services.get_slots(slot.date())
    s = next(x for x in slots if x["start"] == slot)
    assert s["full"] and not s["available"]


def test_min_amount_enforced(customer, products, address):
    from decimal import Decimal

    from apps.cart.models import Cart, CartItem
    from apps.orders import services as osv

    cart = Cart.objects.create(user=customer)
    CartItem.objects.create(cart=cart, product=products[1], quantity=Decimal("1"))  # 3000 < 10000
    with pytest.raises(ServiceError) as e:
        osv.create_order(customer, cart, address=address, slot_start=future_slot(), payment_method="cash")
    assert e.value.get_codes() == "min_amount"
