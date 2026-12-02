import hashlib
import json
import logging
import re
import secrets
import urllib.parse
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.common.exceptions import ServiceError

from .models import OTPCode, User

log = logging.getLogger(__name__)


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 9:
        digits = "998" + digits
    if not (len(digits) == 12 and digits.startswith("998")):
        raise ServiceError(_("Enter a valid Uzbek phone number (+998 XX XXX XX XX)."), "invalid_phone")
    return "+" + digits


def _hash(phone: str, code: str) -> str:
    return hashlib.sha256(f"{settings.SECRET_KEY}:{phone}:{code}".encode()).hexdigest()


def _send_sms(phone: str, text: str):
    if settings.SMS_BACKEND == "console":
        print(f"\n=== SMS to {phone}: {text} ===\n", flush=True)
        return
    # Eskiz.uz: obtain token then send
    base = "https://notify.eskiz.uz/api"
    data = urllib.parse.urlencode({"email": settings.ESKIZ_EMAIL, "password": settings.ESKIZ_PASSWORD}).encode()
    with urllib.request.urlopen(urllib.request.Request(f"{base}/auth/login", data=data), timeout=10) as r:
        token = json.load(r)["data"]["token"]
    body = urllib.parse.urlencode({"mobile_phone": phone.lstrip("+"), "message": text, "from": "4546"}).encode()
    req = urllib.request.Request(f"{base}/message/sms/send", data=body, headers={"Authorization": f"Bearer {token}"})
    urllib.request.urlopen(req, timeout=10).read()


def request_otp(raw_phone: str) -> str:
    phone = normalize_phone(raw_phone)
    now = timezone.now()
    window_start = now - timedelta(seconds=settings.OTP_REQUEST_WINDOW_SECONDS)
    if OTPCode.objects.filter(phone=phone, created_at__gte=window_start).count() >= settings.OTP_REQUEST_LIMIT:
        raise ServiceError(_("Too many code requests. Please try again later."), "rate_limited", status_code=429)
    code = "".join(secrets.choice("0123456789") for _i in range(settings.OTP_LENGTH))
    OTPCode.objects.create(
        phone=phone,
        code_hash=_hash(phone, code),
        expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
    )
    try:
        _send_sms(phone, _("Bazaar confirmation code: %(code)s") % {"code": code})
    except Exception:  # noqa: BLE001
        log.exception("SMS sending failed")
        raise ServiceError(_("Could not send SMS. Please try again."), "sms_failed", status_code=502)
    return phone


def verify_otp(raw_phone: str, code: str) -> User:
    phone = normalize_phone(raw_phone)
    otp = OTPCode.objects.filter(phone=phone, used=False).first()
    if not otp or otp.expires_at < timezone.now():
        raise ServiceError(_("The code has expired. Request a new one."), "otp_expired")
    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        raise ServiceError(_("Too many wrong attempts. Request a new code."), "otp_locked", status_code=429)
    otp.attempts += 1
    if not secrets.compare_digest(otp.code_hash, _hash(phone, (code or "").strip())):
        otp.save(update_fields=["attempts"])
        raise ServiceError(_("Wrong code."), "otp_wrong")
    otp.used = True
    otp.save(update_fields=["used", "attempts"])
    user, _created = User.objects.get_or_create(phone=phone)
    if not user.is_active:
        raise ServiceError(_("Account is disabled."), "inactive", status_code=403)
    return user
