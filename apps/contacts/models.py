"""Modèles de consentement parental (mineurs) et demandes de contact (EF-16, EF-25)."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from apps.knowledge.models import Program, School


class ParentalConsentStatus(models.TextChoices):
    PENDING = "pending", "En attente de validation parentale"
    GRANTED = "granted", "Accordé"
    REVOKED = "revoked", "Révoqué"


class ContactRequestStatus(models.TextChoices):
    PENDING_CONSENT = "pending_consent", "En attente de consentement parental"
    SUBMITTED = "submitted", "Soumise (prête pour transmission)"
    TRANSMITTED_BY_ADMIN = "transmitted_by_admin", "Transmise à l'établissement"
    IN_REVIEW = "in_review", "En cours d'examen"
    ACCEPTED = "accepted", "Acceptée"
    ENROLLED = "enrolled", "Inscrit(e)"
    REJECTED = "rejected", "Refusée"
    CANCELLED = "cancelled", "Annulée"


class ParentalConsent(models.Model):
    """Preuve horodatée de consentement parental pour élève mineur (CDC v2 §9.4)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="parental_consents",
    )
    parent_name = models.CharField(max_length=150)
    parent_email = models.EmailField()
    parent_phone_e164 = models.CharField(max_length=20, blank=True)
    token_hash = models.CharField(max_length=64, unique=True)
    consent_version = models.CharField(max_length=32, default="2026-v1")
    status = models.CharField(
        max_length=20,
        choices=ParentalConsentStatus.choices,
        default=ParentalConsentStatus.PENDING,
        db_index=True,
    )
    expires_at = models.DateTimeField()
    granted_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    granted_ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Consent({self.student_id}, {self.status})"


class ContactRequest(models.Model):
    """Demande de mise en relation élève -> établissement (avec double confirmation V2 prête)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="contact_requests",
    )
    school = models.ForeignKey(
        School,
        on_delete=models.PROTECT,
        related_name="contact_requests",
    )
    program = models.ForeignKey(
        Program,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="contact_requests",
    )
    motivation_message = models.TextField(blank=True)
    student_consent_at = models.DateTimeField()
    parental_consent = models.ForeignKey(
        ParentalConsent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contact_requests",
    )
    status = models.CharField(
        max_length=32,
        choices=ContactRequestStatus.choices,
        default=ContactRequestStatus.SUBMITTED,
        db_index=True,
    )
    transmitted_at = models.DateTimeField(null=True, blank=True)
    transmitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transmitted_contact_requests",
    )
    admin_notes = models.TextField(blank=True)
    # Double confirmation d'inscription effective (prêt pour commissions V2)
    student_confirmed_enrollment_at = models.DateTimeField(null=True, blank=True)
    school_confirmed_enrollment_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def is_double_confirmed_enrolled(self) -> bool:
        return (
            self.student_confirmed_enrollment_at is not None
            and self.school_confirmed_enrollment_at is not None
        )

    def __str__(self) -> str:
        return f"ContactRequest({self.student_id} -> {self.school_id}, {self.status})"
