from datetime import date as date_cls
from datetime import datetime, timedelta

from django.db.models import Count
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.common.exceptions import ServiceError

from .models import DeliverySettings


def _slot_starts_for(day: date_cls, cfg: DeliverySettings):
    tz = timezone.get_current_timezone()
    for h in range(cfg.open_hour, cfg.close_hour):
        yield timezone.make_aware(datetime(day.year, day.month, day.day, h, 0), tz)


def _booked_counts(starts):
    from apps.orders.models import Order

    if not starts:
        return {}
    rows = (
        Order.objects.filter(delivery_slot_start__in=starts)
        .exclude(status=Order.Status.CANCELLED)
        .values("delivery_slot_start")
        .annotate(n=Count("id"))
    )
    return {r["delivery_slot_start"]: r["n"] for r in rows}


def get_slots(day: date_cls):
    cfg = DeliverySettings.load()
    now = timezone.localtime()
    earliest = now + timedelta(hours=cfg.lead_time_hours)
    starts = list(_slot_starts_for(day, cfg))
    booked = _booked_counts(starts)
    out = []
    for s in starts:
        too_soon = s < earliest
        full = booked.get(s, 0) >= cfg.slot_capacity
        out.append({
            "start": s,
            "end": s + timedelta(hours=1),
            "available": not too_soon and not full,
            "full": full,
            "too_soon": too_soon,
        })
    return out


def validate_slot(slot_start: datetime) -> datetime:
    """Raises ServiceError if the slot is not bookable. Call inside the order transaction."""
    cfg = DeliverySettings.load()
    local = timezone.localtime(slot_start)
    if local.minute or local.second or local.microsecond:
        raise ServiceError(_("Delivery slot must start on the hour."), "bad_slot")
    if not (cfg.open_hour <= local.hour < cfg.close_hour):
        raise ServiceError(_("Selected time is outside working hours."), "outside_hours")
    now = timezone.localtime()
    if local < now + timedelta(hours=cfg.lead_time_hours):
        raise ServiceError(
            _("Delivery must be at least %(h)s hours from now.") % {"h": cfg.lead_time_hours}, "too_soon"
        )
    if local.date() > now.date() + timedelta(days=cfg.days_ahead):
        raise ServiceError(_("Selected date is too far ahead."), "too_far")
    if _booked_counts([local]).get(local, 0) >= cfg.slot_capacity:
        raise ServiceError(_("This time slot is full. Choose another one."), "slot_full", status_code=409)
    return local
