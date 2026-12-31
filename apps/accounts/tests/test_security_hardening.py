"""Tests de non-régression pour le durcissement sécurité (lockout, 2FA admin, IP, prod URLs)."""

import re
from datetime import timedelta

import pytest
from django.core import mail
from django.test import RequestFactory
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.backoffice.models import AuditLog
from apps.contacts.views import _client_ip


@pytest.mark.django_db
def test_login_locks_account_after_five_failures_and_logs_admin_audit():
    admin = User.objects.create_superuser(
        email="sec.admin@tchadelan.td",
        password="StrongPassword!2026",
        first_name="Sec",
        last_name="Admin",
    )
    client = APIClient()

    for _ in range(5):
        resp = client.post(
            "/api/v1/auth/login/",
            {"identifier": admin.email, "password": "WrongPassword!"},
            format="json",
        )
        assert resp.status_code == 401

    admin.refresh_from_db()
    assert admin.failed_login_attempts == 5
    assert admin.is_locked is True
    assert AuditLog.objects.filter(action="admin_account_locked", target_id=str(admin.id)).exists()

    # Même avec le bon mot de passe, le compte verrouillé est rejeté en 429
    blocked = client.post(
        "/api/v1/auth/login/",
        {"identifier": admin.email, "password": "StrongPassword!2026"},
        format="json",
    )
    assert blocked.status_code == 429
    assert blocked.data["code"] == "account_locked"

    # Une fois le verrou expiré, la connexion réussit et remet le compteur à 0
    admin.locked_until = timezone.now() - timedelta(minutes=1)
    admin.save(update_fields=["locked_until"])
    ok = client.post(
        "/api/v1/auth/login/",
        {"identifier": admin.email, "password": "StrongPassword!2026"},
        format="json",
    )
    assert ok.status_code == 200
    admin.refresh_from_db()
    assert admin.failed_login_attempts == 0
    assert admin.locked_until is None


@pytest.mark.django_db
def test_admin_2fa_login_flow_and_student_rejection():
    student = User.objects.create_user(
        email="eleve.sec@tchadelan.td",
        password="StrongPassword!2026",
        first_name="Moussa",
        last_name="Ali",
        role=UserRole.STUDENT,
        email_verified_at=timezone.now(),
    )
    admin = User.objects.create_superuser(
        email="super.2fa@tchadelan.td",
        password="StrongPassword!2026",
        first_name="Billy",
        last_name="Admin",
    )
    client = APIClient()

    # Un élève est rejeté dès l'étape 1
    denied = client.post(
        "/api/v1/auth/admin/login/",
        {"identifier": student.email, "password": "StrongPassword!2026"},
        format="json",
    )
    assert denied.status_code == 403
    assert denied.data["code"] == "forbidden_role"

    # Étape 1 : l'admin reçoit un challenge sans JWT
    mail.outbox.clear()
    step1 = client.post(
        "/api/v1/auth/admin/login/",
        {"identifier": admin.email, "password": "StrongPassword!2026"},
        format="json",
    )
    assert step1.status_code == 200
    assert step1.data["requires_2fa"] is True
    assert "access" not in step1.data
    challenge_id = step1.data["challenge_id"]
    assert len(mail.outbox) == 1
    match = re.search(r"\b(\d{6})\b", mail.outbox[0].body)
    assert match is not None
    raw_code = match.group(1)

    # Mauvais code refusé
    bad = client.post(
        "/api/v1/auth/admin/verify-2fa/",
        {"challenge_id": challenge_id, "code": "000000" if raw_code != "000000" else "999999"},
        format="json",
    )
    assert bad.status_code == 400
    assert bad.data["code"] == "invalid_2fa_code"

    # Bon code -> JWT délivrés + AuditLog
    step2 = client.post(
        "/api/v1/auth/admin/verify-2fa/",
        {"challenge_id": challenge_id, "code": raw_code},
        format="json",
    )
    assert step2.status_code == 200
    assert "access" in step2.data
    assert "refresh" in step2.data
    assert step2.data["user"]["role"] == UserRole.SUPER_ADMIN
    assert AuditLog.objects.filter(
        action="admin_login_2fa_success", target_id=str(admin.id)
    ).exists()

    # Rejeu du même code interdit
    replay = client.post(
        "/api/v1/auth/admin/verify-2fa/",
        {"challenge_id": challenge_id, "code": raw_code},
        format="json",
    )
    assert replay.status_code == 400


def test_client_ip_uses_rightmost_proxy_entry():
    factory = RequestFactory()
    req = factory.post(
        "/api/v1/contacts/consent/confirm/",
        HTTP_X_FORWARDED_FOR="1.2.3.4, 156.38.73.159",
        REMOTE_ADDR="10.0.0.1",
    )
    assert _client_ip(req) == "156.38.73.159"


@pytest.mark.django_db
def test_password_reset_all_profiles_revokes_tokens_and_prevents_enumeration():
    client = APIClient()

    # Anti-énumération : e-mail inconnu -> 200 neutre sans envoi
    mail.outbox.clear()
    unknown = client.post(
        "/api/v1/auth/password-reset/request/",
        {"email": "inconnu@tchadelan.td"},
        format="json",
    )
    assert unknown.status_code == 200
    assert len(mail.outbox) == 0

    # Flux complet sur un compte admin (également valable pour élève)
    admin = User.objects.create_superuser(
        email="reset.admin@tchadelan.td",
        password="OldPassword!2026",
        first_name="Reset",
        last_name="Admin",
    )
    login_resp = client.post(
        "/api/v1/auth/login/",
        {"identifier": admin.email, "password": "OldPassword!2026"},
        format="json",
    )
    old_refresh = login_resp.data["refresh"]

    # Demande de code
    mail.outbox.clear()
    req = client.post(
        "/api/v1/auth/password-reset/request/",
        {"email": admin.email},
        format="json",
    )
    assert req.status_code == 200
    assert len(mail.outbox) == 1
    match = re.search(r"\b(\d{6})\b", mail.outbox[0].body)
    assert match is not None
    raw_code = match.group(1)

    # Mauvais code refusé
    bad = client.post(
        "/api/v1/auth/password-reset/confirm/",
        {
            "email": admin.email,
            "code": "111111" if raw_code != "111111" else "222222",
            "new_password": "NewStrongPassword!2026",
        },
        format="json",
    )
    assert bad.status_code == 400
    assert bad.data["code"] == "invalid_reset_code"

    # Bon code -> mot de passe changé + refresh tokens révoqués + AuditLog
    ok = client.post(
        "/api/v1/auth/password-reset/confirm/",
        {
            "email": admin.email,
            "code": raw_code,
            "new_password": "NewStrongPassword!2026",
        },
        format="json",
    )
    assert ok.status_code == 200
    assert AuditLog.objects.filter(
        action="admin_password_reset_completed", target_id=str(admin.id)
    ).exists()

    # Ancien refresh token blackliste
    refresh_denied = client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": old_refresh},
        format="json",
    )
    assert refresh_denied.status_code == 401

    # Connexion réussie avec le nouveau mot de passe
    new_login = client.post(
        "/api/v1/auth/login/",
        {"identifier": admin.email, "password": "NewStrongPassword!2026"},
        format="json",
    )
    assert new_login.status_code == 200
