from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken


@database_sync_to_async
def _get_user(token):
    from apps.accounts.models import User

    try:
        uid = AccessToken(token)["user_id"]
        return User.objects.get(pk=uid, is_active=True)
    except Exception:  # noqa: BLE001
        return AnonymousUser()


class JWTQueryAuthMiddleware:
    """Authenticates WebSocket connections using ?token=<access jwt>."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        qs = parse_qs(scope.get("query_string", b"").decode())
        token = (qs.get("token") or [None])[0]
        scope["user"] = await _get_user(token) if token else AnonymousUser()
        return await self.inner(scope, receive, send)
