"""Tests TDD de la base de connaissances, du circuit éditorial et de la neutralité."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User, UserRole
from apps.knowledge.models import (
    Article,
    Career,
    EditorialStatus,
    GuideResource,
    Program,
    School,
    SchoolSubmission,
)

pytestmark = pytest.mark.django_db


def _create_user(*, email: str, role: str) -> User:
    return User.objects.create_user(
        email=email,
        password="StrongPass!2026",
        first_name="Test",
        last_name="User",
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


def test_admin_knowledge_requires_content_editor_role() -> None:
    student = _create_user(email="eleve@example.td", role=UserRole.STUDENT)
    client = _client_for(student)
    resp = client.get("/api/v1/admin/programs/")
    assert resp.status_code == 403


def test_program_editorial_workflow_tchad_rule_and_public_visibility() -> None:
    editor = _create_user(email="editeur@example.td", role=UserRole.CONTENT_EDITOR)
    editor_client = _client_for(editor)
    public_client = APIClient()

    # Création en brouillon sans sources ni débouchés Tchad
    create = editor_client.post(
        "/api/v1/admin/programs/",
        {
            "slug": "genie-civil-btp",
            "title": "Génie Civil & BTP",
            "level": "Licence / Ingénieur",
            "duration_years": 3,
            "summary": "Conception et suivi des infrastructures.",
            "compatible_series": ["C", "D", "E"],
            "key_subjects": ["Mathématiques", "Physique"],
            "riasec_codes": ["R", "I"],
            "indicative_cost_min_fcfa": 350000,
            "indicative_cost_max_fcfa": 950000,
            "outlets_by_zone": {"africa": ["Routes & ouvrages d'art"]},
            "confidence_level": "high",
            "sources": [],
        },
        format="json",
    )
    assert create.status_code == 201, create.json()
    program_id = create.json()["id"]

    # Publier directement depuis draft -> refusé (verification_required)
    direct_pub = editor_client.post(f"/api/v1/admin/programs/{program_id}/publish/")
    assert direct_pub.status_code == 400
    assert direct_pub.json()["code"] == "verification_required"

    # Vérifier sans source -> refusé (sources_required)
    no_src = editor_client.post(f"/api/v1/admin/programs/{program_id}/verify/")
    assert no_src.status_code == 400
    assert no_src.json()["code"] == "sources_required"

    # Ajout source mais toujours sans débouchés au Tchad -> refusé (tchad_outlets_required)
    editor_client.patch(
        f"/api/v1/admin/programs/{program_id}/",
        {"sources": [{"label": "INSEED & MESRI Tchad 2025", "type": "official"}]},
        format="json",
    )
    no_tchad = editor_client.post(f"/api/v1/admin/programs/{program_id}/verify/")
    assert no_tchad.status_code == 400
    assert no_tchad.json()["code"] == "tchad_outlets_required"

    # Ajout débouchés Tchad -> verify puis publish réussissent
    editor_client.patch(
        f"/api/v1/admin/programs/{program_id}/",
        {
            "outlets_by_zone": {
                "tchad": ["Conducteur de travaux", "Ingénieur BTP"],
                "africa": ["Chef de projet infrastructures"],
            }
        },
        format="json",
    )
    verify = editor_client.post(f"/api/v1/admin/programs/{program_id}/verify/")
    assert verify.status_code == 200
    assert verify.json()["status"] == EditorialStatus.VERIFIED

    # Invisible publiquement tant que seulement 'verified'
    assert public_client.get("/api/v1/public/programs/").json()["count"] == 0

    publish = editor_client.post(f"/api/v1/admin/programs/{program_id}/publish/")
    assert publish.status_code == 200
    assert publish.json()["status"] == EditorialStatus.PUBLISHED

    # Désormais visible et filtrable par série et zone
    pub_list = public_client.get("/api/v1/public/programs/?series=C&zone=tchad")
    assert pub_list.status_code == 200
    assert pub_list.json()["count"] == 1
    assert pub_list.json()["results"][0]["slug"] == "genie-civil-btp"

    pub_detail = public_client.get("/api/v1/public/programs/genie-civil-btp/")
    assert pub_detail.status_code == 200
    assert pub_detail.json()["sources"][0]["label"] == "INSEED & MESRI Tchad 2025"


def test_career_sensitive_salary_sources_and_freshness_12_18_months() -> None:
    editor = _create_user(email="editeur2@example.td", role=UserRole.CONTENT_EDITOR)
    client = _client_for(editor)

    career = Career.objects.create(
        slug="ingenieur-reseaux",
        title="Ingénieur Réseaux & Sécurité",
        description="Administration et sécurisation des réseaux d'entreprise.",
        salary_ranges_by_zone={"tchad": "400 000 - 900 000 FCFA/mois"},
        sources=[{"label": "Estimation forum", "type": "estimate"}],
    )
    # 1 seule source non officielle pour donnée salariale -> bloqué
    resp_fail = client.post(f"/api/v1/admin/careers/{career.id}/verify/")
    assert resp_fail.status_code == 400
    assert resp_fail.json()["code"] == "sensitive_data_sources_required"

    # 2e source ajoutée -> verify + publish OK
    career.sources.append({"label": "Entretien DSI N'Djamena 2026", "type": "interview"})
    career.save()
    assert client.post(f"/api/v1/admin/careers/{career.id}/verify/").status_code == 200
    assert client.post(f"/api/v1/admin/careers/{career.id}/publish/").status_code == 200

    career.refresh_from_db()
    assert career.is_stale_warning is False
    assert career.is_rag_eligible is True

    # > 12 mois : avertissement affiché mais encore éligible RAG jusqu'à 18 mois
    career.verified_at = timezone.now() - timedelta(days=400)
    career.save(update_fields=["verified_at"])
    assert career.is_stale_warning is True
    assert career.is_rag_eligible is True

    # > 18 mois : exclu de la recherche RAG
    career.verified_at = timezone.now() - timedelta(days=560)
    career.save(update_fields=["verified_at"])
    assert career.is_stale_warning is True
    assert career.is_rag_eligible is False


def test_school_directory_neutrality_linking_submissions_guides_and_articles() -> None:
    editor = _create_user(email="admin@example.td", role=UserRole.ADMIN)
    student = _create_user(email="eleve2@example.td", role=UserRole.STUDENT)
    editor_client = _client_for(editor)
    student_client = _client_for(student)
    public_client = APIClient()

    now = timezone.now()
    School.objects.create(
        slug="academie-a-non-partenaire",
        name="Académie A (Publique)",
        country="Tchad",
        city="N'Djamena",
        zone="tchad",
        is_partner=False,
        status=EditorialStatus.PUBLISHED,
        sources=[{"label": "MESRI Tchad", "type": "official"}],
        verified_at=now,
        published_at=now,
    )
    partner_school = School.objects.create(
        slug="universite-b-partenaire",
        name="Université B (Partenaire)",
        country="Sénégal",
        city="Dakar",
        zone="africa",
        is_partner=True,
        status=EditorialStatus.PUBLISHED,
        sources=[{"label": "Convention 2026", "type": "official"}],
        verified_at=now,
        published_at=now,
    )
    program = Program.objects.create(
        slug="informatique",
        title="Ingénierie Informatique",
        level="Licence",
        summary="Développement logiciel et systèmes.",
        outlets_by_zone={"tchad": ["Développeur"]},
        sources=[{"label": "Observatoire emploi", "type": "official"}],
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )

    # Neutralité : l'ordre alphabétique prime, non-partenaire en 1er, is_partner visible
    schools_resp = public_client.get("/api/v1/public/schools/")
    assert schools_resp.status_code == 200
    names = [item["name"] for item in schools_resp.json()["results"]]
    assert names == ["Académie A (Publique)", "Université B (Partenaire)"]
    assert schools_resp.json()["results"][0]["is_partner"] is False
    assert schools_resp.json()["results"][1]["is_partner"] is True

    # Association filière -> établissement + détail public
    link = editor_client.post(
        f"/api/v1/admin/schools/{partner_school.id}/programs/",
        {"program": str(program.id), "tuition_fcfa": 750000},
        format="json",
    )
    assert link.status_code == 201
    school_detail = public_client.get("/api/v1/public/schools/universite-b-partenaire/")
    assert school_detail.status_code == 200
    assert school_detail.json()["programs"][0]["program"]["slug"] == "informatique"

    # Soumission établissement (EF-22) : acknowledge + review
    sub = SchoolSubmission.objects.create(
        school=partner_school,
        school_name_raw="Université B",
        submitted_by_email="contact@univb.sn",
        payload={"tuition_fcfa": 750000},
    )
    assert editor_client.post(f"/api/v1/admin/submissions/{sub.id}/acknowledge/").status_code == 200
    rev = editor_client.post(
        f"/api/v1/admin/submissions/{sub.id}/review/",
        {"status": "published", "review_notes": "Fiche mise à jour."},
        format="json",
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "published"

    # Guides (EF-17) réservés aux connectés ; Articles (EF-03) publics
    GuideResource.objects.create(
        slug="modele-cv-lyceen",
        title="Modèle de CV lycéen",
        category="cv",
        content_markdown="# CV",
        is_published=True,
    )
    Article.objects.create(
        slug="bourses-2026",
        title="Calendrier des bourses 2026",
        body_markdown="Contenu public",
        is_published=True,
        published_at=now,
    )
    assert public_client.get("/api/v1/guides/").status_code == 401
    assert student_client.get("/api/v1/guides/").json()["count"] == 1
    assert public_client.get("/api/v1/public/articles/").json()["count"] == 1
