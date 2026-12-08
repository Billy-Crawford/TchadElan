"""Modèles du questionnaire RIASEC et des sessions d'orientation (EF-11, EF-15)."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class RiasecCode(models.TextChoices):
    R = "R", "Réaliste (Technique & Terrain)"
    I = "I", "Investigateur (Sciences & Analyse)"  # noqa: E741
    A = "A", "Artistique (Création & Expression)"
    S = "S", "Social (Aide, Santé & Enseignement)"
    E = "E", "Entreprenant (Gestion, Commerce & Leadership)"
    C = "C", "Conventionnel (Organisation, Finance & Droit)"


class OrientationQuestion(models.Model):
    """Question du test RIASEC adaptée aux lycéens tchadiens."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.PositiveSmallIntegerField(unique=True)
    code = models.CharField(max_length=1, choices=RiasecCode.choices, db_index=True)
    text = models.CharField(max_length=320)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return f"Q{self.order} ({self.code}) — {self.text[:45]}"


class OrientationSession(models.Model):
    """Résultat horodaté d'un test d'orientation et recommandations neutres associées."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orientation_sessions",
    )
    school_year = models.CharField(max_length=16, blank=True)
    grade_level = models.CharField(max_length=24, blank=True)
    series = models.CharField(max_length=24, blank=True)
    answers = models.JSONField(default=dict)
    scores = models.JSONField(default=dict)
    top_codes = models.JSONField(default=list)
    recommended_programs = models.JSONField(default=list)
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-completed_at"]

    def __str__(self) -> str:
        return f"Session({self.user_id}, {','.join(self.top_codes)})"
