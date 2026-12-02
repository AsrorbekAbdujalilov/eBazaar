import uuid
from decimal import Decimal

from apps.cart.models import Cart


def test_guest_cart_requires_token(api):
    assert api.get("/api/v1/cart/").status_code == 400


def test_guest_add_and_totals_exclude_inactive(api, products):
    a, b, c = products
    tok = str(uuid.uuid4())
    r = api.post("/api/v1/cart/items/", {"product": a.pk, "quantity": "1.5"}, format="json", HTTP_X_CART_TOKEN=tok)
    assert r.status_code == 201 and r.data["total"] == 15000
    api.post("/api/v1/cart/items/", {"product": b.pk, "quantity": "2"}, format="json", HTTP_X_CART_TOKEN=tok)
    assert api.get("/api/v1/cart/", HTTP_X_CART_TOKEN=tok).data["total"] == 21000


def test_quantity_step_validation(api, products):
    a = products[0]
    r = api.post("/api/v1/cart/items/", {"product": a.pk, "quantity": "0.7"}, format="json", HTTP_X_CART_TOKEN=str(uuid.uuid4()))
    assert r.status_code == 400


def test_guest_cart_merges_on_login(api, products, monkeypatch):
    from apps.accounts.models import User
    from apps.cart.services import add_item, merge_guest_cart

    a, b, _ = products
    user = User.objects.create_user(phone="+998909999999")
    mine = Cart.objects.create(user=user)
    add_item(mine, a, Decimal("1"))
    tok = uuid.uuid4()
    guest = Cart.objects.create(token=tok)
    add_item(guest, a, Decimal("1.5"))
    add_item(guest, b, Decimal("2"))
    merge_guest_cart(user, str(tok))
    mine.refresh_from_db()
    qty = {i.product_id: i.quantity for i in mine.items.all()}
    assert qty == {a.pk: Decimal("2.5"), b.pk: Decimal("2")}
    assert not Cart.objects.filter(token=tok).exists()


def test_merge_via_otp_verify(api, products, monkeypatch):
    box = []
    monkeypatch.setattr("apps.accounts.services._send_sms", lambda p, t: box.append(t.split(": ")[-1]))
    a = products[0]
    tok = str(uuid.uuid4())
    api.post("/api/v1/cart/items/", {"product": a.pk, "quantity": "1"}, format="json", HTTP_X_CART_TOKEN=tok)
    api.post("/api/v1/auth/otp/request/", {"phone": "+998905555555"}, format="json")
    r = api.post("/api/v1/auth/otp/verify/", {"phone": "+998905555555", "code": box[-1]}, format="json", HTTP_X_CART_TOKEN=tok)
    api.credentials(HTTP_AUTHORIZATION="Bearer " + r.data["access"])
    cart = api.get("/api/v1/cart/")
    assert len(cart.data["items"]) == 1 and cart.data["total"] == 10000
