"""Tests TDD du consentement parental (mineurs), des demandes de contact et double confirmation."""

from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from django.core import mail
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User, UserRole
from apps.backoffice.models import AuditLog
from apps.contacts.models import ContactRequestStatus, ParentalConsentStatus
from apps.knowledge.models import EditorialStatus, Program, School
from apps.profiles.services import ensure_student_profile

pytestmark = pytest.mark.django_db


def _extract_token(body: str) -> str:
    for chunk in body.split():
        if "token=" in chunk:
            return parse_qs(urlparse(chunk).query)["token"][0]
    raise AssertionError("Jeton de consentement introuvable dans l'e-mail.")


def _create_user(*, email: str, role: str, age_years: int | None = None) -> User:
    user = User.objects.create_user(
        email=email,
        password="StrongPass!2026",
        first_name="Moussa",
        last_name="Oumar",
        role=role,
        email_verified_at=timezone.now(),
        accepted_terms_at=timezone.now(),
        accepted_terms_version="2026-v1",
    )
    if role == UserRole.STUDENT:
        profile = ensure_student_profile(user)
        if age_years is not None:
            profile.birth_date = timezone.localdate() - timedelta(days=age_years * 365 + 15)
            profile.save(update_fields=["birth_date"])
    return user


def _client_for(user: User) -> APIClient:
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _published_school_and_program() -> tuple[School, Program]:
    now = timezone.now()
    school = School.objects.create(
        slug="sup-management-dakar",
        name="Sup'Management Dakar",
        country="Sénégal",
        city="Dakar",
        zone="africa",
        is_partner=True,
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )
    program = Program.objects.create(
        slug="ingenierie-reseaux",
        title="Ingénierie Réseaux",
        level="Licence",
        summary="Réseaux et sécurité.",
        outlets_by_zone={"tchad": ["Administrateur réseau"]},
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )
    return school, program


def test_minor_contact_requires_parental_consent_before_admin_transmission() -> None:
    school, program = _published_school_and_program()
    minor = _create_user(email="mineur@example.td", role=UserRole.STUDENT, age_years=16)
    other_student = _create_user(email="autre@example.td", role=UserRole.STUDENT, age_years=19)
    admin_user = _create_user(email="admin@example.td", role=UserRole.ADMIN)

    minor_client = _client_for(minor)
    other_client = _client_for(other_student)
    admin_client = _client_for(admin_user)
    public_client = APIClient()

    # Consentement élève obligatoire
    no_consent = minor_client.post(
        "/api/v1/contacts/",
        {"school": str(school.id), "student_consent": False},
        format="json",
    )
    assert no_consent.status_code == 400
    assert no_consent.json()["code"] == "student_consent_required"

    # Mineur sans coordonnées parent -> rejeté (parent_contact_required)
    no_parent = minor_client.post(
        "/api/v1/contacts/",
        {"school": str(school.id), "program": str(program.id), "student_consent": True},
        format="json",
    )
    assert no_parent.status_code == 400
    assert no_parent.json()["code"] == "parent_contact_required"

    # Création avec parent -> pending_consent + email envoyé au parent
    mail.outbox.clear()
    created = minor_client.post(
        "/api/v1/contacts/",
        {
            "school": str(school.id),
            "program": str(program.id),
            "motivation_message": "Très motivé par les réseaux.",
            "student_consent": True,
            "parent_name": "Abakar Oumar",
            "parent_email": "parent.abakar@example.td",
            "parent_phone": "66112233",
        },
        format="json",
    )
    assert created.status_code == 201, created.json()
    req_data = created.json()
    req_id = req_data["id"]
    assert req_data["status"] == ContactRequestStatus.PENDING_CONSENT
    assert req_data["parental_consent"]["status"] == ParentalConsentStatus.PENDING
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["parent.abakar@example.td"]

    # L'admin NE PEUT PAS transmettre tant que le parent n'a pas confirmé
    blocked_transmit = admin_client.post(f"/api/v1/admin/contacts/{req_id}/transmit/")
    assert blocked_transmit.status_code == 400
    assert blocked_transmit.json()["code"] == "parental_consent_required"

    # Anti-IDOR : autre élève ne voit pas cette demande
    assert other_client.get(f"/api/v1/contacts/{req_id}/").status_code == 404

    # Parent confirme via lien e-mail -> débloque la demande vers 'submitted'
    token = _extract_token(mail.outbox[0].body)
    confirm = public_client.post(
        "/api/v1/contacts/consent/confirm/",
        {"token": token},
        format="json",
    )
    assert confirm.status_code == 200
    assert confirm.json()["status"] == ParentalConsentStatus.GRANTED

    after_consent = minor_client.get(f"/api/v1/contacts/{req_id}/")
    assert after_consent.status_code == 200
    assert after_consent.json()["status"] == ContactRequestStatus.SUBMITTED

    # Désormais l'admin peut transmettre -> audit log créé
    transmitted = admin_client.post(
        f"/api/v1/admin/contacts/{req_id}/transmit/",
        {"admin_notes": "Dossier transmis par courriel officiel."},
        format="json",
    )
    assert transmitted.status_code == 200
    assert transmitted.json()["status"] == ContactRequestStatus.TRANSMITTED_BY_ADMIN
    assert AuditLog.objects.filter(action="contact.transmitted", target_id=req_id).exists()


def test_adult_contact_birth_date_check_and_double_confirmation() -> None:
    school, program = _published_school_and_program()
    no_birth = _create_user(email="sansdate@example.td", role=UserRole.STUDENT, age_years=None)
    adult = _create_user(email="majeur@example.td", role=UserRole.STUDENT, age_years=19)
    admin_user = _create_user(email="admin2@example.td", role=UserRole.ADMIN)

    # Sans date de naissance -> refusé pour vérifier majorité/minorité
    resp_missing_dob = _client_for(no_birth).post(
        "/api/v1/contacts/",
        {"school": str(school.id), "student_consent": True},
        format="json",
    )
    assert resp_missing_dob.status_code == 400
    assert resp_missing_dob.json()["code"] == "birth_date_required"

    # Majeur -> directement 'submitted' sans consentement parental
    adult_client = _client_for(adult)
    admin_client = _client_for(admin_user)
    created = adult_client.post(
        "/api/v1/contacts/",
        {"school": str(school.id), "program": str(program.id), "student_consent": True},
        format="json",
    )
    assert created.status_code == 201
    req_id = created.json()["id"]
    assert created.json()["status"] == ContactRequestStatus.SUBMITTED

    assert admin_client.post(f"/api/v1/admin/contacts/{req_id}/transmit/").status_code == 200
    upd = admin_client.post(
        f"/api/v1/admin/contacts/{req_id}/status/",
        {"status": "enrolled", "confirm_school_enrollment": True},
        format="json",
    )
    assert upd.status_code == 200
    assert upd.json()["is_double_confirmed_enrolled"] is False

    student_conf = adult_client.post(f"/api/v1/contacts/{req_id}/confirm-enrollment/")
    assert student_conf.status_code == 200
    assert student_conf.json()["is_double_confirmed_enrolled"] is True
