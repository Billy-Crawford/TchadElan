"""Modèles RAG : chunks vectoriels pgvector, conversations, citations, EF-23 et quotas."""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from pgvector.django import VectorField


class SourceEntityType(models.TextChoices):
    PROGRAM = "program", "Filière"
    CAREER = "career", "Métier"
    SCHOOL = "school", "Établissement"
    GUIDE = "guide", "Guide d'orientation"


class MessageRole(models.TextChoices):
    USER = "user", "Élève"
    ASSISTANT = "assistant", "Conseiller IA"


class UnansweredStatus(models.TextChoices):
    OPEN = "open", "À traiter"
    IN_PROGRESS = "in_progress", "En cours de recherche"
    RESOLVED = "resolved", "Résolue & intégrée"


class KnowledgeChunk(models.Model):
    """Segment indexé d'une fiche publiée avec embedding pgvector (768 dims)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entity_type = models.CharField(max_length=24, choices=SourceEntityType.choices)
    entity_id = models.UUIDField(db_index=True)
    entity_slug = models.SlugField(max_length=160)
    source_title = models.CharField(max_length=220)
    source_label = models.CharField(max_length=255)
    zone = models.CharField(max_length=24, blank=True)
    confidence_level = models.CharField(max_length=16, default="medium")
    verified_at = models.DateTimeField(db_index=True)
    chunk_index = models.PositiveSmallIntegerField(default=0)
    content = models.TextField()
    embedding = VectorField(dimensions=768, null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["entity_type", "entity_slug", "chunk_index"]
        constraints = [
            models.UniqueConstraint(
                fields=["entity_type", "entity_id", "chunk_index"],
                name="uniq_chunk_entity_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"Chunk({self.entity_type}:{self.entity_slug}#{self.chunk_index})"


class ChatConversation(models.Model):
    """Fil de discussion entre un élève et le conseiller d'orientation IA."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_conversations",
    )
    title = models.CharField(max_length=180, default="Nouvelle discussion")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class ChatMessage(models.Model):
    """Message élève ou réponse RAG sourcée du conseiller IA."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        ChatConversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=16, choices=MessageRole.choices)
    content = models.TextField()
    citations = models.JSONField(default=list, blank=True)
    is_refusal = models.BooleanField(default=False, db_index=True)
    flagged_distress = models.BooleanField(default=False, db_index=True)
    max_similarity = models.FloatField(null=True, blank=True)
    tokens_in = models.PositiveIntegerField(default=0)
    tokens_out = models.PositiveIntegerField(default=0)
    estimated_cost_usd = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        default=Decimal("0.000000"),
    )
    latency_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class UnansweredQuestion(models.Model):
    """File des questions hors base sans réponse (EF-23) — strictement 0 PII."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question_text = models.TextField()
    anonymous_profile_context = models.JSONField(default=dict, blank=True)
    max_similarity = models.FloatField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=UnansweredStatus.choices,
        default=UnansweredStatus.OPEN,
        db_index=True,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_unanswered_questions",
    )
    resolution_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class DailyChatUsage(models.Model):
    """Compteur journalier par élève pour limiter les coûts LLM."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="daily_chat_usages",
    )
    usage_date = models.DateField(db_index=True)
    message_count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "usage_date"],
                name="uniq_user_chat_date",
            ),
        ]
