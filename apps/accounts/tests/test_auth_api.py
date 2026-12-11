"""Tests d'intégration pour l'authentification, l'activation e-mail et le schéma OpenAPI."""

import re
from datetime import timedelta

import pytest
from django.core import mail
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerificationToken, User

pytestmark = pytest.mark.django_db


def _extract_code_from_email(body: str) -> str:
    match = re.search(r"\b(\d{6})\b", body)
    if not match:
        raise AssertionError("Code d'activation à 6 chiffres introuvable dans l'e-mail.")
    return match.group(1)


def _register_payload(**overrides) -> dict:
    payload = {
        "email": "Moussa.Ali@Example.TD",
        "phone": "66123456",
        "password": "StrongPass!2026",
        "first_name": "Moussa",
        "last_name": "Ali",
        "accept_terms": True,
    }
    payload.update(overrides)
    return payload


def test_health_check_and_openapi_schema() -> None:
    client = APIClient()

    health = client.get("/api/health/")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "database": "ok", "version": "1.0.0"}
    assert "X-Request-ID" in health

    schema = client.get("/api/schema/")
    assert schema.status_code == 200


def test_register_requires_terms_and_valid_phone() -> None:
    client = APIClient()

    no_terms = client.post(
        "/api/v1/auth/register/",
        _register_payload(accept_terms=False),
        format="json",
    )
    assert no_terms.status_code == 400

    bad_phone = client.post(
        "/api/v1/auth/register/",
        _register_payload(phone="123"),
        format="json",
    )
    assert bad_phone.status_code == 400


def test_full_free_auth_lifecycle_email_and_phone_login() -> None:
    client = APIClient()

    # 1. Inscription
    reg = client.post("/api/v1/auth/register/", _register_payload(), format="json")
    assert reg.status_code == 201, reg.json()
    body = reg.json()
    assert body["email"] == "moussa.ali@example.td"
    assert body["phone_e164"] == "+23566123456"
    assert body["is_email_verified"] is False
    assert body["accepted_terms_version"] == "2026-v1"
    assert len(mail.outbox) == 1

    user = User.objects.get(email="moussa.ali@example.td")
    assert hasattr(user, "student_profile")

    # 2. Connexion bloquée tant que l'e-mail n'est pas activé
    blocked = client.post(
        "/api/v1/auth/login/",
        {"identifier": "moussa.ali@example.td", "password": "StrongPass!2026"},
        format="json",
    )
    assert blocked.status_code == 403
    assert blocked.json()["code"] == "email_not_verified"

    # 3. Activation via le code à 6 chiffres reçu par e-mail
    code = _extract_code_from_email(mail.outbox[0].body)
    assert code in mail.outbox[0].subject
    verify = client.post(
        "/api/v1/auth/verify-email/",
        {"email": "moussa.ali@example.td", "code": code},
        format="json",
    )
    assert verify.status_code == 200
    assert verify.json()["is_email_verified"] is True

    # Réutilisation interdite
    reuse = client.post(
        "/api/v1/auth/verify-email/",
        {"email": "moussa.ali@example.td", "code": code},
        format="json",
    )
    assert reuse.status_code == 400

    # 4. Login par e-mail et par numéro de téléphone tchadien
    login_email = client.post(
        "/api/v1/auth/login/",
        {"identifier": "MOUSSA.ALI@EXAMPLE.TD", "password": "StrongPass!2026"},
        format="json",
    )
    assert login_email.status_code == 200
    tokens = login_email.json()
    assert "access" in tokens and "refresh" in tokens

    login_phone = client.post(
        "/api/v1/auth/login/",
        {"identifier": "66123456", "password": "StrongPass!2026"},
        format="json",
    )
    assert login_phone.status_code == 200

    # 5. Accès /me avec Bearer JWT
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    me = client.get("/api/v1/auth/me/")
    assert me.status_code == 200
    assert me.json()["email"] == "moussa.ali@example.td"

    # 6. Déconnexion & révocation du refresh token
    logout = client.post("/api/v1/auth/logout/", {"refresh": tokens["refresh"]}, format="json")
    assert logout.status_code == 204

    client.credentials()
    refresh_after = client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert refresh_after.status_code == 401


def test_expired_token_and_resend_anti_enumeration() -> None:
    client = APIClient()
    client.post("/api/v1/auth/register/", _register_payload(), format="json")
    code = _extract_code_from_email(mail.outbox[0].body)

    EmailVerificationToken.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    expired = client.post(
        "/api/v1/auth/verify-email/",
        {"email": "moussa.ali@example.td", "code": code},
        format="json",
    )
    assert expired.status_code == 400
    assert expired.json()["code"] == "verification_code_expired"

    # Renvoi sur e-mail inconnu doit rester 200 sans envoyer de mail
    mail.outbox.clear()
    unknown_resend = client.post(
        "/api/v1/auth/resend-verification/",
        {"email": "inconnu@example.td"},
        format="json",
    )
    assert unknown_resend.status_code == 200
    assert len(mail.outbox) == 0

    # Renvoi sur compte non activé envoie un nouveau code à 6 chiffres
    known_resend = client.post(
        "/api/v1/auth/resend-verification/",
        {"email": "moussa.ali@example.td"},
        format="json",
    )
    assert known_resend.status_code == 200
    assert len(mail.outbox) == 1


def test_verification_code_locks_after_five_failed_attempts() -> None:
    client = APIClient()
    client.post("/api/v1/auth/register/", _register_payload(), format="json")
    real_code = _extract_code_from_email(mail.outbox[0].body)
    wrong_code = "000000" if real_code != "000000" else "999999"

    for _ in range(4):
        resp = client.post(
            "/api/v1/auth/verify-email/",
            {"email": "moussa.ali@example.td", "code": wrong_code},
            format="json",
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == "invalid_verification_code"

    fifth = client.post(
        "/api/v1/auth/verify-email/",
        {"email": "moussa.ali@example.td", "code": wrong_code},
        format="json",
    )
    assert fifth.status_code == 400
    assert fifth.json()["code"] == "verification_attempts_exceeded"

    # Le vrai code précédent est désormais invalidé définitivement
    after_lock = client.post(
        "/api/v1/auth/verify-email/",
        {"email": "moussa.ali@example.td", "code": real_code},
        format="json",
    )
    assert after_lock.status_code == 400

    # Un renvoi génère un nouveau code valide
    mail.outbox.clear()
    resend = client.post(
        "/api/v1/auth/resend-verification/",
        {"email": "moussa.ali@example.td"},
        format="json",
    )
    assert resend.status_code == 200
    new_code = _extract_code_from_email(mail.outbox[0].body)
    ok = client.post(
        "/api/v1/auth/verify-email/",
        {"email": "moussa.ali@example.td", "code": new_code},
        format="json",
    )
    assert ok.status_code == 200
    assert ok.json()["is_email_verified"] is True


def test_verification_code_rejects_invalid_format() -> None:
    client = APIClient()
    for bad_code in ("abc", "12345", "1234567"):
        resp = client.post(
            "/api/v1/auth/verify-email/",
            {"email": "moussa.ali@example.td", "code": bad_code},
            format="json",
        )
        assert resp.status_code == 400


def test_asgi_loads_dev_settings_without_https_redirect(monkeypatch, tmp_path) -> None:
    import config.env as env_mod
    from config.settings import dev

    assert getattr(dev, "SECURE_SSL_REDIRECT", False) is False

    fake_root = tmp_path / "backend"
    fake_cfg = fake_root / "config"
    fake_cfg.mkdir(parents=True)
    (fake_root / ".env").write_text(
        "DJANGO_SETTINGS_MODULE=config.settings.dev\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(env_mod, "__file__", str(fake_cfg / "env.py"))
    monkeypatch.delenv("DJANGO_SETTINGS_MODULE", raising=False)
    env_mod.load_project_dotenv()
    assert env_mod.environ.os.environ.get("DJANGO_SETTINGS_MODULE") == "config.settings.dev"


def test_register_email_delivery_failure_returns_502_and_rolls_back_user(monkeypatch) -> None:
    def _failing_send_mail(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr("apps.accounts.services.send_mail", _failing_send_mail)
    client = APIClient()
    resp = client.post("/api/v1/auth/register/", _register_payload(), format="json")
    assert resp.status_code == 502
    assert resp.json()["code"] == "email_delivery_error"
    assert User.objects.filter(email="moussa.ali@example.td").count() == 0
