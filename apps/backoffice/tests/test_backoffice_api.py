"""Tests TDD du back-office (KPIs EF-24, RBAC EF-26, journal AuditLog)."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User, UserRole
from apps.backoffice.models import AuditLog
from apps.contacts.models import ContactRequest, ContactRequestStatus
from apps.knowledge.models import EditorialStatus, Program, School
from apps.orientation.models import OrientationSession

pytestmark = pytest.mark.django_db


def _create_user(email: str, role: str) -> User:
    return User.objects.create_user(
        email=email,
        password="StrongPass!2026",
        first_name="Admin",
        last_name="Test",
        role=role,
        email_verified_at=timezone.now(),
        accepted_terms_at=timezone.now(),
        accepted_terms_version="2026-v1",
    )


def _client_for(user: User) -> APIClient:
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_overview_stats_and_rbac_permissions() -> None:
    now = timezone.now()
    student1 = _create_user("s1@example.td", UserRole.STUDENT)
    _create_user("s2@example.td", UserRole.STUDENT)
    editor = _create_user("editor@example.td", UserRole.CONTENT_EDITOR)
    admin = _create_user("admin@example.td", UserRole.ADMIN)

    # 1 session d'orientation sur 2 élèves -> 50%
    OrientationSession.objects.create(user=student1, top_codes=["I", "R", "C"])

    # 1 filière fraîche + 1 filière > 12 mois
    Program.objects.create(
        slug="prog-frais",
        title="Filière Fraîche",
        level="Licence",
        summary="OK",
        status=EditorialStatus.PUBLISHED,
        verified_at=now - timedelta(days=30),
        published_at=now,
    )
    Program.objects.create(
        slug="prog-ancien",
        title="Filière Ancienne",
        level="Licence",
        summary="À revalider",
        status=EditorialStatus.PUBLISHED,
        verified_at=now - timedelta(days=400),
        published_at=now - timedelta(days=400),
    )
    school = School.objects.create(
        slug="ecole-1",
        name="École 1",
        country="Tchad",
        city="N'Djamena",
        zone="tchad",
        is_partner=True,
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )
    ContactRequest.objects.create(
        student=student1,
        school=school,
        student_consent_at=now,
        status=ContactRequestStatus.TRANSMITTED_BY_ADMIN,
        transmitted_at=now,
    )

    # Élève et content_editor refusés sur /admin/stats/overview/
    assert _client_for(student1).get("/api/v1/admin/stats/overview/").status_code == 403
    assert _client_for(editor).get("/api/v1/admin/stats/overview/").status_code == 403

    resp = _client_for(admin).get("/api/v1/admin/stats/overview/")
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["students_registered"] == 2
    assert stats["students_completed_orientation_test"] == 1
    assert stats["orientation_completion_rate_percent"] == 50.0
    assert stats["published_programs_count"] == 2
    assert stats["stale_programs_count"] == 1
    assert stats["partner_schools_count"] == 1
    assert stats["contact_requests_total"] == 1
    assert stats["contact_requests_transmitted"] == 1


def test_super_admin_role_management_and_audit_log() -> None:
    admin = _create_user("admin@example.td", UserRole.ADMIN)
    super_admin = _create_user("super@example.td", UserRole.SUPER_ADMIN)
    target = _create_user("cible@example.td", UserRole.STUDENT)

    admin_client = _client_for(admin)
    super_client = _client_for(super_admin)

    # Admin simple interdit pour changer les rôles (EF-26 réservé Super-Admin)
    forbidden = admin_client.patch(
        f"/api/v1/admin/users/{target.id}/role/",
        {"role": UserRole.CONTENT_EDITOR},
        format="json",
    )
    assert forbidden.status_code == 403

    # Super-Admin ne peut pas s'auto-rétrograder
    self_demote = super_client.patch(
        f"/api/v1/admin/users/{super_admin.id}/role/",
        {"role": UserRole.STUDENT},
        format="json",
    )
    assert self_demote.status_code == 400
    assert self_demote.json()["code"] == "cannot_demote_self"

    # Promotion valide -> audit log généré
    ok = super_client.patch(
        f"/api/v1/admin/users/{target.id}/role/",
        {"role": UserRole.CONTENT_EDITOR},
        format="json",
    )
    assert ok.status_code == 200
    assert ok.json()["role"] == UserRole.CONTENT_EDITOR
    assert AuditLog.objects.filter(
        action="user.role_changed",
        target_id=str(target.id),
    ).exists()

    logs = admin_client.get("/api/v1/admin/audit-logs/?action=user.role_changed")
    assert logs.status_code == 200
    assert logs.json()["count"] == 1
