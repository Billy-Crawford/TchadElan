"""Modèles éditoriaux : filières, métiers, établissements, contrats, guides et actualités."""

from __future__ import annotations

import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

STALE_WARNING_DAYS = 365
RAG_EXPIRY_DAYS = 548  # ~18 mois (CDC v2 §8.4)


class EditorialStatus(models.TextChoices):
    DRAFT = "draft", "Brouillon"
    VERIFIED = "verified", "Vérifié"
    PUBLISHED = "published", "Publié"
    ARCHIVED = "archived", "Archivé"


class ConfidenceLevel(models.TextChoices):
    HIGH = "high", "Élevé (source officielle récente)"
    MEDIUM = "medium", "Moyen (source unique ou ancienne)"
    LOW = "low", "Faible (estimation professionnel)"


class GeographicZone(models.TextChoices):
    TCHAD = "tchad", "Tchad"
    AFRICA = "africa", "Autre pays d'Afrique"
    EUROPE = "europe", "Europe"


class SubmissionStatus(models.TextChoices):
    RECEIVED = "received", "Reçue"
    ACKNOWLEDGED = "acknowledged", "Accusé de réception envoyé"
    PUBLISHED = "published", "Publiée"
    REJECTED = "rejected", "Refusée"


class GuideCategory(models.TextChoices):
    CHECKLIST = "checklist", "Liste de pièces"
    CV = "cv", "Modèle de CV"
    MOTIVATION = "motivation", "Lettre de motivation"
    GENERAL = "general", "Guide général"


class EditorialMixin(models.Model):
    """Champs de gouvernance éditoriale, sources et fraîcheur (CDC v2 §8-9)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    status = models.CharField(
        max_length=20,
        choices=EditorialStatus.choices,
        default=EditorialStatus.DRAFT,
        db_index=True,
    )
    confidence_level = models.CharField(
        max_length=16,
        choices=ConfidenceLevel.choices,
        default=ConfidenceLevel.MEDIUM,
    )
    sources = models.JSONField(default=list, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True, db_index=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(app_label)s_%(class)s_verified",
    )
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @property
    def is_stale_warning(self) -> bool:
        """True si la fiche n'a pas été revalidée depuis plus de 12 mois."""
        if self.verified_at is None:
            return True
        return timezone.now() - self.verified_at > timedelta(days=STALE_WARNING_DAYS)

    @property
    def is_rag_eligible(self) -> bool:
        """True uniquement si publiée et vérifiée depuis moins de 18 mois."""
        if self.status != EditorialStatus.PUBLISHED or self.verified_at is None:
            return False
        return timezone.now() - self.verified_at <= timedelta(days=RAG_EXPIRY_DAYS)


class Program(EditorialMixin):
    """Fiche Filière (EF-12, EF-20)."""

    slug = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=200)
    level = models.CharField(max_length=80)
    duration_years = models.PositiveSmallIntegerField(default=3)
    summary = models.TextField()
    admission_requirements = models.TextField(blank=True)
    compatible_series = models.JSONField(default=list, blank=True)
    key_subjects = models.JSONField(default=list, blank=True)
    riasec_codes = models.JSONField(default=list, blank=True)
    indicative_cost_min_fcfa = models.PositiveIntegerField(null=True, blank=True)
    indicative_cost_max_fcfa = models.PositiveIntegerField(null=True, blank=True)
    outlets_by_zone = models.JSONField(default=dict, blank=True)
    market_tension_by_zone = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["title"]

    def __str__(self) -> str:
        return self.title


class Career(EditorialMixin):
    """Fiche Métier (EF-13, EF-20)."""

    slug = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    required_skills = models.JSONField(default=list, blank=True)
    typical_employers = models.JSONField(default=list, blank=True)
    salary_ranges_by_zone = models.JSONField(default=dict, blank=True)
    evolution_prospects = models.TextField(blank=True)
    programs = models.ManyToManyField(Program, related_name="careers", blank=True)

    class Meta:
        ordering = ["title"]

    def __str__(self) -> str:
        return self.title


class School(EditorialMixin):
    """Établissement d'enseignement supérieur, partenaire ou non (EF-02, EF-21)."""

    slug = models.SlugField(max_length=160, unique=True)
    name = models.CharField(max_length=220)
    country = models.CharField(max_length=100)
    city = models.CharField(max_length=120)
    zone = models.CharField(max_length=24, choices=GeographicZone.choices)
    is_partner = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=32, blank=True)
    admission_deadlines = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.country})"


class SchoolProgram(models.Model):
    """Offre d'une filière au sein d'un établissement."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="school_programs")
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="school_programs")
    tuition_fcfa = models.PositiveIntegerField(null=True, blank=True)
    admission_notes = models.TextField(blank=True)
    application_deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["school__name", "program__title"]
        constraints = [
            models.UniqueConstraint(fields=["school", "program"], name="uniq_school_program"),
        ]

    def __str__(self) -> str:
        return f"{self.school.name} - {self.program.title}"


class SchoolSubmission(models.Model):
    """Transmission brute d'informations par un établissement (EF-22)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(
        School,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="submissions",
    )
    school_name_raw = models.CharField(max_length=220)
    submitted_by_email = models.EmailField()
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=24,
        choices=SubmissionStatus.choices,
        default=SubmissionStatus.RECEIVED,
    )
    received_at = models.DateTimeField(auto_now_add=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_submissions",
    )
    review_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-received_at"]


class PartnerContract(models.Model):
    """Contrat de partenariat (modèle prêt en V1 pour facturation/suivi V2)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="partner_contracts")
    commission_rate_percent = models.DecimalField(max_digits=5, decimal_places=2)
    currency = models.CharField(max_length=8, default="XAF")
    attribution_window_days = models.PositiveSmallIntegerField(default=180)
    starts_at = models.DateField()
    ends_at = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-starts_at"]


class GuideResource(models.Model):
    """Guides et modèles de dossier de candidature pour les élèves (EF-17)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=200)
    category = models.CharField(
        max_length=24,
        choices=GuideCategory.choices,
        default=GuideCategory.GENERAL,
    )
    summary = models.TextField(blank=True)
    content_markdown = models.TextField()
    is_published = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "title"]

    def __str__(self) -> str:
        return self.title


class Article(models.Model):
    """Actualités et contenus éditoriaux du site vitrine (EF-03)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(max_length=160, unique=True)
    title = models.CharField(max_length=220)
    excerpt = models.TextField(blank=True)
    body_markdown = models.TextField()
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self) -> str:
        return self.title
