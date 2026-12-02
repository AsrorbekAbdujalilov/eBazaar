import pytest
from django.test import override_settings

from apps.accounts.models import OTPCode, User


def _last_code(monkeypatch_store):
    return monkeypatch_store[-1]


@pytest.fixture
def sent(monkeypatch):
    box = []
    monkeypatch.setattr("apps.accounts.services._send_sms", lambda phone, text: box.append(text.split(": ")[-1]))
    return box


def test_otp_flow_login_creates_user(api, sent):
    r = api.post("/api/v1/auth/otp/request/", {"phone": "90 123 45 67"}, format="json")
    assert r.status_code == 200 and r.data["phone"] == "+998901234567"
    r = api.post("/api/v1/auth/otp/verify/", {"phone": "+998901234567", "code": sent[-1]}, format="json")
    assert r.status_code == 200 and "access" in r.data and r.data["user"]["role"] == "customer"
    assert User.objects.filter(phone="+998901234567").exists()


def test_otp_wrong_code_and_lock(api, sent):
    api.post("/api/v1/auth/otp/request/", {"phone": "+998901234567"}, format="json")
    for _i in range(5):
        r = api.post("/api/v1/auth/otp/verify/", {"phone": "+998901234567", "code": "000000x"}, format="json")
        assert r.status_code == 400
    r = api.post("/api/v1/auth/otp/verify/", {"phone": "+998901234567", "code": sent[-1]}, format="json")
    assert r.status_code == 429


def test_otp_code_single_use(api, sent):
    api.post("/api/v1/auth/otp/request/", {"phone": "+998901234567"}, format="json")
    code = sent[-1]
    assert api.post("/api/v1/auth/otp/verify/", {"phone": "+998901234567", "code": code}, format="json").status_code == 200
    assert api.post("/api/v1/auth/otp/verify/", {"phone": "+998901234567", "code": code}, format="json").status_code == 400


def test_otp_request_rate_limit(api, sent):
    for _i in range(3):
        assert api.post("/api/v1/auth/otp/request/", {"phone": "+998901234567"}, format="json").status_code == 200
    r = api.post("/api/v1/auth/otp/request/", {"phone": "+998901234567"}, format="json")
    assert r.status_code == 429
    assert OTPCode.objects.count() == 3


def test_invalid_phone(api):
    assert api.post("/api/v1/auth/otp/request/", {"phone": "123"}, format="json").status_code == 400


def test_error_message_language(api):
    r = api.post("/api/v1/auth/otp/request/", {"phone": "123"}, format="json", HTTP_ACCEPT_LANGUAGE="ru")
    assert "номер" in str(r.data["detail"])
