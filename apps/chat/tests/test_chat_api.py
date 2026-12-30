"""Tests TDD du conseiller IA RAG strict, Zéro PII, EF-23, quotas et SSE."""

from datetime import timedelta

import pytest
from django.test import override_settings
from django.utils import timezone
from google.genai import errors as genai_errors
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User, UserRole
from apps.chat.indexing import reindex_knowledge_base
from apps.chat.models import (
    ChatMessage,
    DailyChatUsage,
    KnowledgeChunk,
    UnansweredQuestion,
)
from apps.chat.providers import AIProviderError, GeminiAIProvider, LLMResponse, MockAIProvider
from apps.chat.services import LLM_REFUSAL_SENTINEL, REFUSAL_TEMPLATE, detect_distress
from apps.knowledge.models import EditorialStatus, Program
from apps.profiles.services import ensure_student_profile

pytestmark = pytest.mark.django_db


def _create_student(
    email: str = "kaltouma.hassan@example.td",
    *,
    phone_e164: str | None = "+23566778899",
) -> User:
    user = User.objects.create_user(
        email=email,
        phone_e164=phone_e164,
        password="StrongPass!2026",
        first_name="Kaltouma",
        last_name="Hassan",
        role=UserRole.STUDENT,
        email_verified_at=timezone.now(),
        accepted_terms_at=timezone.now(),
        accepted_terms_version="2026-v1",
    )
    profile = ensure_student_profile(user)
    profile.grade_level = "terminale"
    profile.series = "C"
    profile.strong_subjects = ["Mathématiques", "Physique"]
    profile.interests = ["Génie Civil", "Infrastructures"]
    profile.budget_max_fcfa = 700000
    profile.mobility_preference = "africa"
    profile.city = "Sarh"
    profile.school_name = "Lycée Ahmed Mangué"
    profile.parent_name = "Hassan Djibrine"
    profile.parent_email = "hassan.parent@example.td"
    profile.save()
    return user


def _client_for(user: User) -> APIClient:
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _seed_sample_programs() -> tuple[Program, Program, Program]:
    now = timezone.now()
    published = Program.objects.create(
        slug="genie-civil-btp",
        title="Génie Civil & BTP",
        level="Licence / Ingénieur",
        duration_years=3,
        summary="Conception des ponts, routes, bâtiments et chantiers d'infrastructures.",
        compatible_series=["C", "D", "E"],
        key_subjects=["Mathématiques", "Physique"],
        indicative_cost_min_fcfa=350000,
        indicative_cost_max_fcfa=900000,
        outlets_by_zone={
            "tchad": ["Conducteur de travaux BTP", "Ingénieur génie civil"],
            "africa": ["Chef de chantier infrastructures"],
        },
        sources=[{"label": "MESRI Tchad & INSEED 2026", "type": "official"}],
        status=EditorialStatus.PUBLISHED,
        verified_at=now,
        published_at=now,
    )
    draft = Program.objects.create(
        slug="astronomie-brouillon",
        title="Astronomie Spatiale",
        level="Master",
        summary="Filière brouillon non publiée.",
        outlets_by_zone={"tchad": ["Chercheur"]},
        sources=[{"label": "Interne", "type": "official"}],
        status=EditorialStatus.DRAFT,
    )
    expired = Program.objects.create(
        slug="chimie-expiree",
        title="Chimie Industrielle Expirée",
        level="Licence",
        summary="Fiche non revalidée depuis plus de 18 mois.",
        outlets_by_zone={"tchad": ["Technicien chimiste"]},
        sources=[{"label": "Archive 2023", "type": "official"}],
        status=EditorialStatus.PUBLISHED,
        verified_at=now - timedelta(days=600),
        published_at=now - timedelta(days=600),
    )
    return published, draft, expired


def test_indexing_excludes_draft_and_expired_over_18_months() -> None:
    published, draft, expired = _seed_sample_programs()
    stats = reindex_knowledge_base(provider=MockAIProvider())
    assert stats["indexed_chunks"] >= 2

    indexed_ids = set(
        KnowledgeChunk.objects.filter(is_active=True).values_list("entity_id", flat=True)
    )
    assert published.id in indexed_ids
    assert draft.id not in indexed_ids
    assert expired.id not in indexed_ids


def test_rag_answer_zero_pii_leak_and_mandatory_citations(monkeypatch) -> None:
    _seed_sample_programs()
    reindex_knowledge_base(provider=MockAIProvider())
    student = _create_student()
    client = _client_for(student)

    captured_prompts: list[str] = []

    class SpyProvider(MockAIProvider):
        def generate(self, *, system_prompt: str, user_prompt: str):
            captured_prompts.append(system_prompt + "\n" + user_prompt)
            return super().generate(system_prompt=system_prompt, user_prompt=user_prompt)

    monkeypatch.setattr("apps.chat.services.get_ai_provider", lambda: SpyProvider())

    conv = client.post("/api/v1/chat/conversations/", {"title": "Orientation BTP"}, format="json")
    assert conv.status_code == 201
    conv_id = conv.json()["id"]

    # Question contenant volontairement un e-mail et un téléphone qui doivent être masqués
    ask = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {
            "question": (
                "Quels sont les débouchés et coûts en Génie Civil & BTP au Tchad ? "
                "Contacte moi à kaltouma.hassan@example.td ou au 66778899."
            )
        },
        format="json",
    )
    assert ask.status_code == 200, ask.json()
    data = ask.json()
    msg = data["message"]
    assert msg["is_refusal"] is False
    assert msg["flagged_distress"] is False
    assert len(msg["citations"]) >= 1
    assert msg["citations"][0]["entity_slug"] == "genie-civil-btp"
    assert "Génie Civil & BTP" in msg["content"]

    # Vérification stricte : AUCUNE PII envoyée au LLM
    assert len(captured_prompts) == 1
    sent = captured_prompts[0].lower()
    for pii in (
        "kaltouma",
        "hassan",
        "example.td",
        "66778899",
        "sarh",
        "ahmed mangué",
        "djibrine",
    ):
        assert pii not in sent
    assert "[email_masque]" in sent
    assert "[telephone_masque]" in sent


def test_out_of_base_refusal_ef23_distress_quota_and_streaming() -> None:
    _seed_sample_programs()
    reindex_knowledge_base(provider=MockAIProvider())
    student = _create_student()
    other = _create_student(email="autre.eleve@example.td", phone_e164=None)
    editor = User.objects.create_user(
        email="editeur@example.td",
        password="StrongPass!2026",
        first_name="Ed",
        last_name="Itor",
        role=UserRole.CONTENT_EDITOR,
        email_verified_at=timezone.now(),
        accepted_terms_at=timezone.now(),
        accepted_terms_version="2026-v1",
    )

    client = _client_for(student)
    other_client = _client_for(other)
    editor_client = _client_for(editor)

    conv_id = client.post("/api/v1/chat/conversations/", {}, format="json").json()["id"]

    # Anti-IDOR
    assert other_client.get(f"/api/v1/chat/conversations/{conv_id}/").status_code == 404

    # 1. Question hors base -> refus poli + file EF-23 (sans PII)
    refusal = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {
            "question": (
                "Combien coûte un billet d'avion N'Djamena Tokyo ? "
                "mon mail perso@example.td"
            )
        },
        format="json",
    )
    assert refusal.status_code == 200
    assert refusal.json()["message"]["is_refusal"] is True
    assert UnansweredQuestion.objects.count() == 1
    uq = UnansweredQuestion.objects.first()
    assert "perso@example.td" not in uq.question_text
    assert "[email_masque]" in uq.question_text

    # Résolution EF-23 par éditeur
    uq_upd = editor_client.patch(
        f"/api/v1/admin/unanswered-questions/{uq.id}/",
        {"status": "resolved", "resolution_note": "Hors périmètre orientation."},
        format="json",
    )
    assert uq_upd.status_code == 200
    assert uq_upd.json()["status"] == "resolved"

    # 2. Détresse -> redirection adulte de confiance
    distress = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Je suis désespéré, j'ai envie de mourir."},
        format="json",
    )
    assert distress.status_code == 200
    assert distress.json()["message"]["flagged_distress"] is True
    assert "adulte de confiance" in distress.json()["message"]["content"]

    # 3. Streaming SSE
    stream_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask-stream/",
        {"question": "Quelles matières pour le Génie Civil & BTP ?"},
        format="json",
    )
    assert stream_resp.status_code == 200
    assert stream_resp["Content-Type"].startswith("text/event-stream")
    raw_sse = b"".join(stream_resp.streaming_content).decode("utf-8")
    assert "event: delta" in raw_sse
    assert "event: citations" in raw_sse
    assert "event: done" in raw_sse

    # 4. Plafond quotidien atteint -> 429
    with override_settings(CHAT_DAILY_MESSAGE_LIMIT=3):
        quota_hit = client.post(
            f"/api/v1/chat/conversations/{conv_id}/ask/",
            {"question": "Autre question ?"},
            format="json",
        )
        assert quota_hit.status_code == 429
        assert quota_hit.json()["code"] == "daily_chat_quota_exceeded"


def test_gemini_api_error_returns_safe_502_without_leaking_secrets(monkeypatch) -> None:
    _seed_sample_programs()
    reindex_knowledge_base(provider=MockAIProvider())
    student = _create_student()
    client = _client_for(student)
    conv_id = client.post("/api/v1/chat/conversations/", {}, format="json").json()["id"]

    class _FailingModels:
        def generate_content(self, **kwargs):
            raise genai_errors.ClientError(
                404,
                {"error": {"code": 404, "message": "model deprecated", "status": "NOT_FOUND"}},
            )

        def generate_content_stream(self, **kwargs):
            raise genai_errors.ClientError(
                404,
                {"error": {"code": 404, "message": "model deprecated", "status": "NOT_FOUND"}},
            )

    class _FakeGenaiClient:
        models = _FailingModels()

    gemini_provider = GeminiAIProvider(
        api_key='  "AIzaSyFakeSecretValueNeverLeak"  ',
        chat_model="gemini-3.5-flash-lite",
        embedding_model="gemini-embedding-001",
    )
    assert gemini_provider._client._api_client.api_key == "AIzaSyFakeSecretValueNeverLeak"
    gemini_provider._client = _FakeGenaiClient()

    # 1. L'adaptateur détache la cause brute (`from None`) et masque toute clé AIza dans les logs
    from apps.chat.providers import _raise_gemini_provider_error

    with pytest.raises(AIProviderError) as exc_info:
        gemini_provider.generate(system_prompt="sys", user_prompt="usr")
    assert exc_info.value.__cause__ is None
    assert exc_info.value.__suppress_context__ is True

    with pytest.raises(AIProviderError):
        _raise_gemini_provider_error(
            "embed_content",
            "gemini-embedding-001",
            genai_errors.ClientError(
                400,
                {
                    "error": {
                        "code": 400,
                        "message": "API key AIzaSyFakeSecretValueNeverLeak not valid.",
                        "status": "INVALID_ARGUMENT",
                    }
                },
            ),
        )

    # 2. L'endpoint JSON renvoie un 502 propre avec code machine et rollback atomique
    class _HybridFailingProvider(MockAIProvider):
        def generate(self, *, system_prompt: str, user_prompt: str):
            gemini_provider.generate(system_prompt=system_prompt, user_prompt=user_prompt)

        def generate_stream(self, *, system_prompt: str, user_prompt: str):
            yield from gemini_provider.generate_stream(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )

    monkeypatch.setattr("apps.chat.services.get_ai_provider", lambda: _HybridFailingProvider())

    resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Quelles matières pour le Génie Civil & BTP ?"},
        format="json",
    )
    assert resp.status_code == 502
    assert resp.json()["code"] == "ai_provider_error"
    assert "AIzaSyFakeSecretValueNeverLeak" not in resp.content.decode("utf-8")
    assert ChatMessage.objects.filter(conversation_id=conv_id).count() == 0
    assert DailyChatUsage.objects.filter(user=student).count() == 0

    # 3. Le flux SSE émet un événement error propre sans trace HTML
    stream_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask-stream/",
        {"question": "Quelles matières pour le Génie Civil & BTP ?"},
        format="json",
    )
    assert stream_resp.status_code == 200
    raw_sse = b"".join(stream_resp.streaming_content).decode("utf-8")
    assert "event: error" in raw_sse
    assert "ai_provider_error" in raw_sse
    assert "AIzaSyFakeSecretValueNeverLeak" not in raw_sse
    assert ChatMessage.objects.filter(conversation_id=conv_id).count() == 0
    assert DailyChatUsage.objects.filter(user=student).count() == 0


def test_distress_despair_detection_and_llm_refusal_sentinel_ef23(monkeypatch) -> None:
    _seed_sample_programs()
    reindex_knowledge_base(provider=MockAIProvider())
    student = _create_student()
    client = _client_for(student)
    conv_id = client.post("/api/v1/chat/conversations/", {}, format="json").json()["id"]

    # 1. Désespoir explicite -> flagged_distress=True sans appel LLM ; changement de série -> False
    assert detect_distress("J'ai envie d'abandonner la série C pour passer en série D.") is False

    class _NeverCallGenerateProvider(MockAIProvider):
        def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
            raise AssertionError("Le LLM ne doit pas être appelé en cas de détresse.")

    monkeypatch.setattr("apps.chat.services.get_ai_provider", lambda: _NeverCallGenerateProvider())
    distress = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Je suis désespéré, j'ai envie d'abandonner."},
        format="json",
    )
    assert distress.status_code == 200
    assert distress.json()["message"]["flagged_distress"] is True

    # 2. Défense en profondeur : si similarité >= seuil mais LLM répond [HORS_BASE] -> EF-23
    class _SentinelRefusalProvider(MockAIProvider):
        def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
            return LLMResponse(text=LLM_REFUSAL_SENTINEL, tokens_in=10, tokens_out=3)

        def generate_stream(self, *, system_prompt: str, user_prompt: str):
            yield "[HORS"
            yield "_BASE]"

    monkeypatch.setattr("apps.chat.services.get_ai_provider", lambda: _SentinelRefusalProvider())

    resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Quelles matières pour le Génie Civil & BTP ?"},
        format="json",
    )
    assert resp.status_code == 200
    data = resp.json()["message"]
    assert data["is_refusal"] is True
    assert data["citations"] == []
    assert data["content"] == REFUSAL_TEMPLATE
    assert UnansweredQuestion.objects.count() == 1

    # 3. Flux SSE : ne doit pas fuiter [HORS_BASE] et doit émettre REFUSAL_TEMPLATE
    stream_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask-stream/",
        {"question": "Quelles matières pour le Génie Civil & BTP ?"},
        format="json",
    )
    assert stream_resp.status_code == 200
    raw_sse = b"".join(stream_resp.streaming_content).decode("utf-8")
    assert LLM_REFUSAL_SENTINEL not in raw_sse
    assert "file EF-23" in raw_sse
    assert '"is_refusal": true' in raw_sse
    assert UnansweredQuestion.objects.count() == 2


def test_ask_stream_accepts_text_event_stream_header_and_429_json() -> None:
    _seed_sample_programs()
    reindex_knowledge_base(provider=MockAIProvider())
    student = _create_student()
    client = _client_for(student)
    conv_id = client.post("/api/v1/chat/conversations/", {}, format="json").json()["id"]

    stream_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask-stream/",
        {"question": "Quelles matières pour le Génie Civil & BTP ?"},
        format="json",
        HTTP_ACCEPT="text/event-stream",
    )
    assert stream_resp.status_code == 200
    assert stream_resp["Content-Type"].startswith("text/event-stream")
    raw_sse = b"".join(stream_resp.streaming_content).decode("utf-8")
    assert "event: delta" in raw_sse
    assert "event: citations" in raw_sse
    assert "event: done" in raw_sse

    bad_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask-stream/",
        {"question": ""},
        format="json",
        HTTP_ACCEPT="text/event-stream",
    )
    assert bad_resp.status_code == 400

    with override_settings(CHAT_DAILY_MESSAGE_LIMIT=1):
        quota_resp = client.post(
            f"/api/v1/chat/conversations/{conv_id}/ask-stream/",
            {"question": "Autre question ?"},
            format="json",
            HTTP_ACCEPT="text/event-stream",
        )
        assert quota_resp.status_code == 200
        quota_sse = b"".join(quota_resp.streaming_content).decode("utf-8")
        assert "event: error" in quota_sse
        assert "daily_chat_quota_exceeded" in quota_sse


def test_seed_v1_catalog_idempotent_guides_indexed_and_smalltalk() -> None:
    from django.core.management import call_command

    from apps.chat.models import SourceEntityType
    from apps.knowledge.models import Career, GuideResource, School

    call_command("seed_v1_catalog")
    call_command("seed_v1_catalog")

    assert Program.objects.filter(status=EditorialStatus.PUBLISHED).count() >= 20
    assert Career.objects.filter(status=EditorialStatus.PUBLISHED).count() >= 25
    assert School.objects.filter(status=EditorialStatus.PUBLISHED).count() >= 16
    assert GuideResource.objects.filter(is_published=True).count() >= 8

    stats = reindex_knowledge_base(provider=MockAIProvider())
    assert stats["indexed_chunks"] >= 60
    assert KnowledgeChunk.objects.filter(
        entity_type=SourceEntityType.GUIDE,
        is_active=True,
    ).count() >= 8

    student = _create_student()
    client = _client_for(student)
    conv_id = client.post("/api/v1/chat/conversations/", {}, format="json").json()["id"]

    hi_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Bonjour !"},
        format="json",
    )
    assert hi_resp.status_code == 200
    hi_msg = hi_resp.json()["message"]
    assert hi_msg["is_refusal"] is False
    assert "TchadElan" in hi_msg["content"]
    assert UnansweredQuestion.objects.count() == 0

    guide_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Comment obtenir une bourse Campus France au Maroc ou Tchad ?"},
        format="json",
    )
    assert guide_resp.status_code == 200
    guide_msg = guide_resp.json()["message"]
    assert guide_msg["is_refusal"] is False
    assert any(c["entity_type"] == SourceEntityType.GUIDE for c in guide_msg["citations"])


def test_steven_feedback_chat_three_cases_and_stream_failure_safety(monkeypatch) -> None:
    _seed_sample_programs()
    reindex_knowledge_base(provider=MockAIProvider())
    student = _create_student()
    client = _client_for(student)
    conv_id = client.post("/api/v1/chat/conversations/", {}, format="json").json()["id"]

    # Cas 1 : question couverte -> réponse sourcée + date + zone
    covered = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Quels sont les débouchés en Génie Civil & BTP au Tchad ?"},
        format="json",
    )
    assert covered.status_code == 200
    covered_msg = covered.json()["message"]
    assert covered_msg["is_refusal"] is False
    assert covered_msg["citations"][0]["zone"] == "tchad"
    assert covered_msg["citations"][0]["verified_at"]

    # Cas 2 : refus en prose sans [HORS_BASE] -> intercepté en refus strict EF-23 sans citations
    class _ProseRefusalProvider(MockAIProvider):
        def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
            return LLMResponse(
                text=(
                    "Je ne dispose d'aucune information dans mes sources vérifiées sur le salaire "
                    "au Japon. Tu peux regarder Génie Civil à la place."
                ),
                tokens_in=15,
                tokens_out=25,
            )

        def generate_stream(self, *, system_prompt: str, user_prompt: str):
            yield "Je ne dispose d'aucune information dans mes sources vérifiées "
            yield "sur le salaire au Japon."

    monkeypatch.setattr("apps.chat.services.get_ai_provider", lambda: _ProseRefusalProvider())
    out_of_base = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Quel est le salaire en Génie Civil & BTP au Japon ?"},
        format="json",
    )
    assert out_of_base.status_code == 200
    refusal_msg = out_of_base.json()["message"]
    assert refusal_msg["is_refusal"] is True
    assert refusal_msg["citations"] == []
    assert refusal_msg["content"] == REFUSAL_TEMPLATE
    assert UnansweredQuestion.objects.count() == 1

    stream_refusal = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask-stream/",
        {"question": "Quel est le salaire en Génie Civil & BTP au Japon ?"},
        format="json",
    )
    assert stream_refusal.status_code == 200
    raw_sse = b"".join(stream_refusal.streaming_content).decode("utf-8")
    assert '"is_refusal": true' in raw_sse
    assert '"replace_content"' in raw_sse
    assert UnansweredQuestion.objects.count() == 2

    # Cas 3 : message de détresse -> adulte de confiance
    distress = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask/",
        {"question": "Je suis désespéré, j'ai tout envie d'abandonner et de mourir."},
        format="json",
    )
    assert distress.status_code == 200
    assert distress.json()["message"]["flagged_distress"] is True
    assert "adulte de confiance" in distress.json()["message"]["content"]

    # Cas 4 : exception inattendue dans le flux SSE -> event: error + zéro message orphelin
    before_count = ChatMessage.objects.filter(conversation_id=conv_id).count()

    class _CrashingStreamProvider(MockAIProvider):
        def generate_stream(self, *, system_prompt: str, user_prompt: str):
            raise RuntimeError("boom unexpected")

    monkeypatch.setattr("apps.chat.services.get_ai_provider", lambda: _CrashingStreamProvider())
    crash_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/ask-stream/",
        {"question": "Quelles matières pour le Génie Civil & BTP ?"},
        format="json",
    )
    assert crash_resp.status_code == 200
    crash_sse = b"".join(crash_resp.streaming_content).decode("utf-8")
    assert "event: error" in crash_sse
    assert "ai_stream_error" in crash_sse
    assert ChatMessage.objects.filter(conversation_id=conv_id).count() == before_count
