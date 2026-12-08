"""Tests pour le profil élève, l'historique annuel (EF-15) et l'anonymisation LLM."""

from datetime import date, timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User, UserRole
from apps.profiles.services import ensure_student_profile

pytestmark = pytest.mark.django_db


def _create_verified_student() -> User:
    user = User.objects.create_user(
        email="amina@example.td",
        password="StrongPass!2026",
        first_name="Amina",
        last_name="Mahamat",
        phone_e164="+23562123456",
        role=UserRole.STUDENT,
        email_verified_at=timezone.now(),
        accepted_terms_at=timezone.now(),
        accepted_terms_version="2026-v1",
    )
    ensure_student_profile(user)
    return user


def _auth_client_for(user: User) -> APIClient:
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_profile_update_validation_minor_and_snapshots() -> None:
    user = _create_verified_student()
    client = _auth_client_for(user)

    minor_birth_date = (timezone.localdate() - timedelta(days=16 * 365 + 10)).isoformat()
    initial_patch = client.patch(
        "/api/v1/me/profile/",
        {
            "birth_date": minor_birth_date,
            "school_year": "2025-2026",
            "school_name": "Lycée Félix Éboué",
            "city": "N'Djamena",
            "grade_level": "seconde",
            "series": "C",
            "strong_subjects": ["Mathématiques", "Physique"],
            "interests": ["Informatique", "Génie Civil"],
            "budget_min_fcfa": 200000,
            "budget_max_fcfa": 800000,
            "mobility_preference": "africa",
            "parent_name": "Mahamat Oumar",
            "parent_phone_e164": "66001122",
            "parent_email": "parent@example.td",
        },
        format="json",
    )
    assert initial_patch.status_code == 200, initial_patch.json()
    data = initial_patch.json()
    assert data["is_minor"] is True
    assert data["completion_percentage"] == 100
    assert data["parent_phone_e164"] == "+23566001122"

    # Passage en Première l'année suivante -> doit créer un snapshot de la Seconde
    next_year_patch = client.patch(
        "/api/v1/me/profile/",
        {"school_year": "2026-2027", "grade_level": "premiere"},
        format="json",
    )
    assert next_year_patch.status_code == 200

    snapshots = client.get("/api/v1/me/profile/snapshots/")
    assert snapshots.status_code == 200
    results = snapshots.json()["results"]
    assert len(results) == 1
    assert results[0]["grade_level"] == "seconde"
    assert results[0]["school_year"] == "2025-2026"

    # Budget incohérent rejeté
    bad_budget = client.patch(
        "/api/v1/me/profile/",
        {"budget_min_fcfa": 900000, "budget_max_fcfa": 300000},
        format="json",
    )
    assert bad_budget.status_code == 400


def test_anonymized_llm_context_contains_zero_pii() -> None:
    user = _create_verified_student()
    profile = user.student_profile
    profile.birth_date = date(2009, 5, 14)
    profile.school_name = "Lycée National"
    profile.city = "Moundou"
    profile.grade_level = "terminale"
    profile.series = "D"
    profile.strong_subjects = ["SVT", "Chimie"]
    profile.interests = ["Médecine"]
    profile.budget_max_fcfa = 500000
    profile.mobility_preference = "tchad_only"
    profile.parent_name = "Oumar Mahamat"
    profile.parent_phone_e164 = "+23566998877"
    profile.parent_email = "oumar.parent@example.td"
    profile.save()

    ctx = profile.to_anonymized_llm_context()
    assert set(ctx.keys()) == {
        "grade_level",
        "series",
        "strong_subjects",
        "interests",
        "budget_max_fcfa",
        "mobility_preference",
    }
    serialized = str(ctx).lower()
    for pii in (
        "amina",
        "mahamat",
        "example.td",
        "62123456",
        "66998877",
        "moundou",
        "lycée national",
        "2009",
    ):
        assert pii not in serialized
