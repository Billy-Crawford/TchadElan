"""Règles métier éditoriales : vérification, sources, Tchad obligatoire et soumissions."""

from __future__ import annotations

import logging

from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException

from apps.accounts.models import User
from apps.knowledge.models import (
    Career,
    EditorialMixin,
    EditorialStatus,
    Program,
    SchoolSubmission,
    SubmissionStatus,
)

logger = logging.getLogger(__name__)


class EditorialRuleError(APIException):
    """Violation d'une règle éditoriale (sources, Tchad, double validation)."""

    def __init__(self, detail: str, code: str) -> None:
        self.status_code = status.HTTP_400_BAD_REQUEST
        super().__init__(detail=detail, code=code)


def _validate_sources(sources: object) -> list[dict]:
    if not isinstance(sources, list) or not sources:
        raise EditorialRuleError(
            detail="Au moins une source vérifiable est obligatoire avant validation.",
            code="sources_required",
        )
    valid_sources: list[dict] = []
    for src in sources:
        if not isinstance(src, dict) or not str(src.get("label", "")).strip():
            raise EditorialRuleError(
                detail="Chaque source doit contenir un champ 'label' non vide.",
                code="sources_required",
            )
        valid_sources.append(src)
    return valid_sources


def _validate_program_ready(program: Program) -> None:
    _validate_sources(program.sources)
    tchad_outlets = (program.outlets_by_zone or {}).get("tchad")
    has_tchad = bool(tchad_outlets.strip() if isinstance(tchad_outlets, str) else tchad_outlets)
    if not has_tchad:
        raise EditorialRuleError(
            detail="Une filière ne peut être validée/publiée sans débouchés documentés au Tchad.",
            code="tchad_outlets_required",
        )


def _validate_career_ready(career: Career) -> None:
    sources = _validate_sources(career.sources)
    if career.salary_ranges_by_zone:
        has_trusted_type = any(src.get("type") in {"official", "interview"} for src in sources)
        if len(sources) < 2 and not has_trusted_type:
            raise EditorialRuleError(
                detail=(
                    "Les données salariales exigent au moins 2 sources "
                    "ou une source officielle / entretien professionnel."
                ),
                code="sensitive_data_sources_required",
            )


def _validate_item(item: EditorialMixin) -> None:
    if isinstance(item, Program):
        _validate_program_ready(item)
    elif isinstance(item, Career):
        _validate_career_ready(item)
    else:
        _validate_sources(item.sources)


@transaction.atomic
def verify_editorial_item(item: EditorialMixin, verifier: User) -> EditorialMixin:
    """Valide une fiche éditoriale (draft -> verified) et horodate la vérification."""
    _validate_item(item)
    item.status = EditorialStatus.VERIFIED
    item.verified_at = timezone.now()
    item.verified_by = verifier
    item.save(update_fields=["status", "verified_at", "verified_by", "updated_at"])
    logger.info("Editorial item verified model=%s id=%s", item.__class__.__name__, item.id)
    return item


@transaction.atomic
def publish_editorial_item(item: EditorialMixin, publisher: User) -> EditorialMixin:
    """Publie une fiche préalablement vérifiée (verified -> published)."""
    if item.status != EditorialStatus.VERIFIED or item.verified_at is None:
        raise EditorialRuleError(
            detail="La fiche doit d'abord être vérifiée avant d'être publiée.",
            code="verification_required",
        )
    _validate_item(item)
    item.status = EditorialStatus.PUBLISHED
    item.published_at = timezone.now()
    item.save(update_fields=["status", "published_at", "updated_at"])
    logger.info(
        "Editorial item published model=%s id=%s by=%s",
        item.__class__.__name__,
        item.id,
        publisher.id,
    )
    return item


@transaction.atomic
def acknowledge_submission(submission: SchoolSubmission, reviewer: User) -> SchoolSubmission:
    """Enregistre l'accusé de réception d'une soumission d'établissement (SLA 3j)."""
    if submission.status != SubmissionStatus.RECEIVED:
        raise EditorialRuleError(
            detail="Seule une soumission au statut 'received' peut être accusée.",
            code="invalid_submission_transition",
        )
    submission.status = SubmissionStatus.ACKNOWLEDGED
    submission.acknowledged_at = timezone.now()
    submission.reviewed_by = reviewer
    submission.save(update_fields=["status", "acknowledged_at", "reviewed_by"])
    return submission


@transaction.atomic
def review_submission(
    submission: SchoolSubmission,
    reviewer: User,
    new_status: str,
    notes: str = "",
) -> SchoolSubmission:
    """Clôture une soumission d'établissement (published ou rejected, SLA 10j)."""
    if new_status not in {SubmissionStatus.PUBLISHED, SubmissionStatus.REJECTED}:
        raise EditorialRuleError(
            detail="Le statut cible doit être 'published' ou 'rejected'.",
            code="invalid_submission_transition",
        )
    submission.status = new_status
    submission.reviewed_at = timezone.now()
    submission.reviewed_by = reviewer
    submission.review_notes = notes.strip()
    submission.save(update_fields=["status", "reviewed_at", "reviewed_by", "review_notes"])
    return submission
