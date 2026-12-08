"""Modèles du profil élève évolutif et historique annuel."""

from __future__ import annotations

import uuid
from datetime import date

from django.conf import settings
from django.db import models
from django.utils import timezone


class GradeLevel(models.TextChoices):
    SECONDE = "seconde", "Seconde"
    PREMIERE = "premiere", "Première"
    TERMINALE = "terminale", "Terminale"


class BacSeries(models.TextChoices):
    A4 = "A4", "Série A4 (Littéraire)"
    C = "C", "Série C (Maths & Sciences)"
    D = "D", "Série D (Sciences Expérimentales)"
    E = "E", "Série E (Technique)"
    G = "G", "Série G (Gestion / Comptabilité)"
    AUTRE = "autre", "Autre / Non définie"


class MobilityPreference(models.TextChoices):
    TCHAD_ONLY = "tchad_only", "Tchad uniquement"
    AFRICA = "africa", "Tchad ou autre pays d'Afrique"
    EUROPE = "europe", "Europe envisagée"
    ANY = "any", "Ouvert (Tchad, Afrique ou Europe)"


class StudentProfile(models.Model):
    """Profil académique et contraintes d'orientation d'un élève."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    birth_date = models.DateField(null=True, blank=True)
    school_year = models.CharField(max_length=16, blank=True)
    school_name = models.CharField(max_length=180, blank=True)
    city = models.CharField(max_length=120, blank=True)
    grade_level = models.CharField(max_length=24, choices=GradeLevel.choices, blank=True)
    series = models.CharField(max_length=24, choices=BacSeries.choices, blank=True)
    strong_subjects = models.JSONField(default=list, blank=True)
    interests = models.JSONField(default=list, blank=True)
    budget_min_fcfa = models.PositiveIntegerField(null=True, blank=True)
    budget_max_fcfa = models.PositiveIntegerField(null=True, blank=True)
    mobility_preference = models.CharField(
        max_length=24,
        choices=MobilityPreference.choices,
        default=MobilityPreference.ANY,
    )
    parent_name = models.CharField(max_length=150, blank=True)
    parent_phone_e164 = models.CharField(max_length=20, blank=True)
    parent_email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_minor(self) -> bool | None:
        if self.birth_date is None:
            return None
        today: date = timezone.localdate()
        age = (
            today.year
            - self.birth_date.year
            - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
        )
        return age < 18

    @property
    def completion_percentage(self) -> int:
        checks = [
            self.birth_date is not None,
            bool(self.grade_level),
            bool(self.series),
            bool(self.strong_subjects),
            bool(self.interests),
            self.budget_max_fcfa is not None,
            bool(self.mobility_preference),
        ]
        return round((sum(checks) / len(checks)) * 100)

    def to_anonymized_llm_context(self) -> dict[str, object]:
        """Retourne uniquement les attributs utiles au RAG, strictement sans PII."""
        return {
            "grade_level": self.grade_level or None,
            "series": self.series or None,
            "strong_subjects": list(self.strong_subjects or []),
            "interests": list(self.interests or []),
            "budget_max_fcfa": self.budget_max_fcfa,
            "mobility_preference": self.mobility_preference,
        }

    def __str__(self) -> str:
        return f"Profil({self.user_id}, {self.grade_level or 'non défini'})"


class ProfileSnapshot(models.Model):
    """Instantané historique du profil lors d'un changement d'année ou de série (EF-15)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="snapshots",
    )
    school_year = models.CharField(max_length=16, blank=True)
    grade_level = models.CharField(max_length=24, blank=True)
    series = models.CharField(max_length=24, blank=True)
    strong_subjects = models.JSONField(default=list, blank=True)
    interests = models.JSONField(default=list, blank=True)
    budget_max_fcfa = models.PositiveIntegerField(null=True, blank=True)
    mobility_preference = models.CharField(max_length=24, blank=True)
    captured_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-captured_at"]
