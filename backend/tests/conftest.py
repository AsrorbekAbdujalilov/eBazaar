import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Address, User
from apps.catalog.models import Category, Product
from apps.delivery.models import DeliverySettings


@pytest.fixture(autouse=True)
def _cfg(db):
    DeliverySettings.objects.update_or_create(pk=1, defaults=dict(
        open_hour=0, close_hour=24, slot_capacity=2, lead_time_hours=2, days_ahead=3, min_order_amount=10000, delivery_fee=0))


@pytest.fixture
def api():
    return APIClient()


def make_user(phone, role="customer"):
    return User.objects.create_user(phone=phone, role=role)


@pytest.fixture
def customer(db):
    return make_user("+998901111111")


@pytest.fixture
def collector(db):
    return make_user("+998902222221", "collector")


@pytest.fixture
def collector2(db):
    return make_user("+998902222222", "collector")


@pytest.fixture
def courier(db):
    return make_user("+998903333333", "courier")


@pytest.fixture
def products(db):
    cat = Category.objects.create(name="Veg")
    a = Product.objects.create(category=cat, name="Tomato", price=10000, unit="kg", step=Decimal("0.5"), min_qty=Decimal("0.5"))
    b = Product.objects.create(category=cat, name="Dill", price=3000, unit="bunch", step=Decimal(1), min_qty=Decimal(1))
    c = Product.objects.create(category=cat, name="Old", price=5000, unit="kg", is_active=False)
    return a, b, c


def client_for(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.fixture
def address(customer):
    return Address.objects.create(user=customer, street="Navoi 1", city="Toshkent")


def future_slot(hours=5):
    t = timezone.localtime() + timedelta(hours=hours)
    return t.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)


@pytest.fixture
def placed_order(customer, products, address):
    from apps.cart.models import Cart, CartItem
    from apps.orders import services

    cart = Cart.objects.create(user=customer)
    CartItem.objects.create(cart=cart, product=products[0], quantity=Decimal("2"))
    CartItem.objects.create(cart=cart, product=products[1], quantity=Decimal("3"))
    return services.create_order(customer, cart, address=address, slot_start=future_slot(), payment_method="cash")
