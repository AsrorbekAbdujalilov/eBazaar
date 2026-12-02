from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from . import broadcast


class _Base(AsyncJsonWebsocketConsumer):
    group = None

    async def authorized(self) -> bool:
        raise NotImplementedError

    async def connect(self):
        if not self.scope["user"].is_authenticated or not await self.authorized():
            await self.close(code=4403)
            return
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if self.group:
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def push(self, event):
        await self.send_json(event["payload"])


class OrderConsumer(_Base):
    """ws/orders/{id}/ : the customer who owns the order + assigned workers (and admins)."""

    async def authorized(self):
        oid = self.scope["url_route"]["kwargs"]["order_id"]
        self.group = broadcast.order_group(oid)
        return await self._allowed(oid)

    @database_sync_to_async
    def _allowed(self, oid):
        from apps.orders.models import Order

        u = self.scope["user"]
        o = Order.objects.filter(pk=oid).first()
        if not o:
            return False
        if u.role == "admin":
            return True
        if u.role == "customer":
            return o.customer_id == u.pk
        if u.role == "collector":
            return o.collector_id in (None, u.pk)
        if u.role == "courier":
            return o.courier_id in (None, u.pk)
        return False


class WorkerQueueConsumer(_Base):
    """ws/worker/queue/ : collectors/couriers get a ping when queues change."""

    async def authorized(self):
        self.group = broadcast.QUEUE_GROUP
        return self.scope["user"].role in ("collector", "courier", "admin")
