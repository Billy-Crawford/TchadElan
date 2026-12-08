"""Tests TDD du test RIASEC, de la neutralité absolue et de l'anti-IDOR."""

from datetime import date

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User, UserRole
from apps.knowledge.models import (
    EditorialStatus,
    PartnerContract,
    Program,
    School,
    SchoolProgram,
)
from apps.profiles.services import ensure_student_profile

pytestmark = pytest.mark.django_db


def _create_student(email: str, *, series: str = "C", budget: int = 800000) -> User:
    user = User.objects.create_user(
        email=email,
        password="StrongPass!2026",
        first_name="Ali",
        last_name="Hassan",
        role=UserRole.STUDENT,
        email_verified_at=timezone.now(),
        accepted_terms_at=timezone.now(),
        accepted_terms_version="2026-v1",
    )
    profile = ensure_student_profile(user)
    profile.grade_level = "terminale"
    profile.school_year = "2026-2027"
    profile.series = series
    profile.budget_max_fcfa = budget
    profile.mobility_preference = "africa"
    profile.save()
    return user


def _client_for(user: User) -> APIClient:
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_seeded_questions_and_validation_rules() -> None:
    student = _create_student("ali@example.td")
    client = _client_for(student)

    q_resp = client.get("/api/v1/orientation/questions/")
    assert q_resp.status_code == 200
    questions = q_resp.json()
    assert len(questions) == 18
    assert {q["code"] for q in questions} == {"R", "I", "A", "S", "E", "C"}

    # Réponses incomplètes -> 400 incomplete_answers
    incomplete = client.post(
        "/api/v1/orientation/sessions/",
        {"answers": {questions[0]["id"]: 5}},
        format="json",
    )
    assert incomplete.status_code == 400
    assert incomplete.json()["code"] == "incomplete_answers"

    # Score hors 1..5 -> 400
    full_bad = {q["id"]: 6 for q in questions}
    bad_score = client.post(
        "/api/v1/orientation/sessions/",
        {"answers": full_bad},
        format="json",
    )
    assert bad_score.status_code == 400


def test_riasec_scoring_neutral_ranking_and_anti_idor() -> None:
    now = timezone.now()
    # Deux filières publiées identiques sur RIASEC/série/budget,
    # l'une uniquement dans une école non-partenaire, l'autre avec contrat partenaire actif.
    prog_non_partner = Program.objects.create(
        slug="alpha-genie-logiciel",
        title="Alpha Génie Logiciel",
        level="Licence",
        summary="Développement logiciel.",
        compatible_series=["C", "D"],
        riasec_codes=["I", "R"],
        indicative_cost_min_fcfa=300000,
        outlets_by_zone={"tchad": ["Développeur"], "africa": ["Ingénieur logiciel"]},
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )
    prog_partner = Program.objects.create(
        slug="beta-genie-informatique",
        title="Beta Génie Informatique",
        level="Licence",
        summary="Développement et systèmes.",
        compatible_series=["C", "D"],
        riasec_codes=["I", "R"],
        indicative_cost_min_fcfa=300000,
        outlets_by_zone={"tchad": ["Développeur"], "africa": ["Ingénieur systèmes"]},
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )
    # Filière brouillon (doit être exclue même si compatible)
    Program.objects.create(
        slug="brouillon-ia",
        title="Brouillon IA",
        level="Master",
        summary="Non publiée.",
        compatible_series=["C"],
        riasec_codes=["I", "R"],
        outlets_by_zone={"tchad": ["Chercheur"]},
        status=EditorialStatus.DRAFT,
    )

    school_np = School.objects.create(
        slug="ecole-publique",
        name="École Publique N'Djamena",
        country="Tchad",
        city="N'Djamena",
        zone="tchad",
        is_partner=False,
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )
    school_p = School.objects.create(
        slug="institut-partenaire",
        name="Institut Partenaire",
        country="Sénégal",
        city="Dakar",
        zone="africa",
        is_partner=True,
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )
    SchoolProgram.objects.create(school=school_np, program=prog_non_partner)
    SchoolProgram.objects.create(school=school_p, program=prog_partner)
    PartnerContract.objects.create(
        school=school_p,
        commission_rate_percent="15.00",
        starts_at=date(2026, 1, 1),
        is_active=True,
    )

    student_a = _create_student("eleve.a@example.td", series="C", budget=600000)
    student_b = _create_student("eleve.b@example.td", series="A4", budget=200000)
    client_a = _client_for(student_a)
    client_b = _client_for(student_b)

    questions = client_a.get("/api/v1/orientation/questions/").json()
    answers = {}
    for q in questions:
        if q["code"] == "I":
            answers[q["id"]] = 5
        elif q["code"] == "R":
            answers[q["id"]] = 4
        else:
            answers[q["id"]] = 1

    submit = client_a.post("/api/v1/orientation/sessions/", {"answers": answers}, format="json")
    assert submit.status_code == 201, submit.json()
    data = submit.json()
    assert data["top_codes"][:2] == ["I", "R"]
    assert data["scores"]["I"] == 15
    assert data["scores"]["R"] == 12
    assert len(data["top_profiles"]) == 3

    recs = data["recommended_programs"]
    slugs = [r["slug"] for r in recs]
    assert "brouillon-ia" not in slugs
    assert slugs == ["alpha-genie-logiciel", "beta-genie-informatique"]
    # Neutralité stricte : scores rigoureusement égaux malgré le PartnerContract sur Beta
    assert recs[0]["match_score"] == recs[1]["match_score"] == 90
    assert len(recs[0]["reasons"]) >= 3

    # Historique élève A visible, anti-IDOR pour élève B
    history = client_a.get("/api/v1/orientation/sessions/")
    assert history.status_code == 200
    assert history.json()["count"] == 1

    idor_detail = client_b.get(f"/api/v1/orientation/sessions/{data['id']}/")
    assert idor_detail.status_code == 404
