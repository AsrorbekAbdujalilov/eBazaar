import uuid
from decimal import Decimal

from apps.cart.models import Cart, CartItem

from .conftest import client_for


def test_preset_to_cart_skips_inactive(customer, products):
    a, b, c = products
    api = client_for(customer)
    r = api.post("/api/v1/presets/", {"name": "Weekly", "items": [
        {"product_id": a.pk, "quantity": "1"}, {"product_id": b.pk, "quantity": "2"}, {"product_id": c.pk, "quantity": "1"}]}, format="json")
    assert r.status_code == 201, r.data
    b.is_active = False
    b.save()
    r = api.post(f"/api/v1/presets/{r.data['id']}/to-cart/")
    assert r.status_code == 200
    assert r.data["added"] == ["Tomato"] and sorted(r.data["skipped"]) == ["Dill", "Old"]
    assert [i["product"]["id"] for i in r.data["cart"]["items"]] == [a.pk]


def test_preset_from_cart_and_order(customer, products, placed_order):
    api = client_for(customer)
    cart = Cart.objects.get(user=customer)
    CartItem.objects.create(cart=cart, product=products[0], quantity=Decimal("1"))
    assert api.post("/api/v1/presets/from-cart/", {"name": "X"}, format="json").status_code == 201
    r = api.post(f"/api/v1/presets/from-order/{placed_order.pk}/", {"name": "Y"}, format="json")
    assert r.status_code == 201 and len(r.data["items"]) == 2
