import threading

import pytest
from django.db import connection

from apps.common.exceptions import Conflict, PermissionDenied, ServiceError
from apps.orders import services
from apps.orders.models import Order, OrderItem, OrderStatusLog

from .conftest import client_for


def test_order_snapshot_and_cart_cleared(placed_order, customer, products):
    o = placed_order
    assert o.status == "pending" and o.items.count() == 2
    assert o.items.first().name_uz == "Tomato" and o.items.first().unit_price == 10000
    assert customer.cart.items.count() == 0
    assert o.total == 2 * 10000 + 3 * 3000
    products[0].price = 99999
    products[0].save()
    assert Order.objects.get(pk=o.pk).total == 29000  # snapshot unaffected


def test_totals_exclude_unavailable(placed_order, collector):
    o = placed_order
    services.claim_collect(o.pk, collector)
    tomato = o.items.get(name_uz="Tomato")
    services.set_item_status(tomato.pk, "unavailable", collector)
    assert Order.objects.get(pk=o.pk).total == 9000


def test_full_happy_path(placed_order, collector, courier):
    o = placed_order
    services.claim_collect(o.pk, collector)
    for it in o.items.all():
        services.set_item_status(it.pk, "collected", collector)
    services.mark_ready(o.pk, collector)
    services.claim_deliver(o.pk, courier)
    services.mark_delivered(o.pk, courier)
    o.refresh_from_db()
    assert o.status == "delivered" and o.collector == collector and o.courier == courier
    assert list(OrderStatusLog.objects.filter(order=o).values_list("to_status", flat=True)) == [
        "pending", "collecting", "ready_for_pickup", "delivering", "delivered"]


def test_cannot_mark_ready_with_pending_items(placed_order, collector):
    services.claim_collect(placed_order.pk, collector)
    with pytest.raises(ServiceError):
        services.mark_ready(placed_order.pk, collector)


def test_state_machine_permissions(placed_order, collector, courier, customer, collector2):
    o = placed_order
    with pytest.raises(PermissionDenied):
        services.claim_collect(o.pk, courier)         # courier can't collect
    with pytest.raises(PermissionDenied):
        services.claim_collect(o.pk, customer)
    with pytest.raises(Conflict):
        services.claim_deliver(o.pk, courier)         # wrong state
    services.claim_collect(o.pk, collector)
    with pytest.raises(PermissionDenied):
        services.cancel_order(o.pk, customer)          # customer can cancel only while pending -> bad transition for collecting
    with pytest.raises(PermissionDenied):
        services.set_item_status(o.items.first().pk, "collected", collector2)  # not assigned
    with pytest.raises(Conflict):
        services.claim_collect(o.pk, collector2)       # already claimed


def test_customer_cancel_only_pending_and_only_own(placed_order, customer, collector):
    from tests.conftest import make_user

    other = make_user("+998907777777")
    with pytest.raises(PermissionDenied):
        services.cancel_order(placed_order.pk, other)
    services.cancel_order(placed_order.pk, customer)
    assert Order.objects.get(pk=placed_order.pk).status == "cancelled"


def test_admin_can_cancel_any_time(placed_order, collector):
    from tests.conftest import make_user

    admin = make_user("+998900000099", "admin")
    services.claim_collect(placed_order.pk, collector)
    services.cancel_order(placed_order.pk, admin)
    assert Order.objects.get(pk=placed_order.pk).status == "cancelled"


def test_api_role_gating(placed_order, customer, collector, courier):
    assert client_for(customer).get("/api/v1/worker/collect/queue/").status_code == 403
    assert client_for(courier).get("/api/v1/worker/collect/queue/").status_code == 403
    r = client_for(collector).get("/api/v1/worker/collect/queue/")
    assert r.status_code == 200 and len(r.data) == 1
    assert client_for(collector).post(f"/api/v1/worker/orders/{placed_order.pk}/claim-collect/").status_code == 200
    assert client_for(customer).get(f"/api/v1/orders/{placed_order.pk}/").data["status"] == "collecting"


@pytest.mark.django_db(transaction=True)
def test_two_workers_claim_same_order_concurrently(placed_order, collector, collector2):
    if connection.vendor == "sqlite":
        pytest.skip("select_for_update is a no-op on SQLite; run against PostgreSQL (POSTGRES_HOST) for the real race test")
    results = []

    def go(user):
        try:
            services.claim_collect(placed_order.pk, user)
            results.append("ok")
        except Conflict:
            results.append("conflict")
        finally:
            connection.close()

    ts = [threading.Thread(target=go, args=(u,)) for u in (collector, collector2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(results) == ["conflict", "ok"]


def test_second_claim_is_rejected_sequentially(placed_order, collector, collector2):
    services.claim_collect(placed_order.pk, collector)
    with pytest.raises(Conflict):
        services.claim_collect(placed_order.pk, collector2)
    assert Order.objects.get(pk=placed_order.pk).collector == collector
