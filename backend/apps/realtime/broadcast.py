"""Helpers that push JSON events `{type, data}` to WebSocket groups."""
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction


def order_group(order_id) -> str:
    return f"order_{order_id}"


QUEUE_GROUP = "worker_queue"


def _send(group: str, event_type: str, data: dict):
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(group, {"type": "push", "payload": {"type": event_type, "data": data}})


def send_after_commit(group: str, event_type: str, data: dict):
    transaction.on_commit(lambda: _send(group, event_type, data))
