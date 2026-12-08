"""Règles métier : consentement mineurs, demandes de contact et transmission admin."""

from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException

from apps.accounts.models import User
from apps.accounts.validators import normalize_phone_e164
from apps.backoffice.services import record_audit_event
from apps.contacts.models import (
    ContactRequest,
    ContactRequestStatus,
    ParentalConsent,
    ParentalConsentStatus,
)
from apps.knowledge.models import EditorialStatus, Program, School
from apps.profiles.services import ensure_student_profile

logger = logging.getLogger(__name__)
CONSENT_TTL_DAYS = 7


class ContactRuleError(APIException):
    """Violation d'une règle de consentement ou de transition de demande."""

    def __init__(self, detail: str, code: str) -> None:
        self.status_code = status.HTTP_400_BAD_REQUEST
        super().__init__(detail=detail, code=code)


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _send_parent_consent_email(consent: ParentalConsent, *, student: User, school: School) -> None:
    raw_token = secrets.token_urlsafe(32)
    consent.token_hash = _hash_token(raw_token)
    consent.expires_at = timezone.now() + timedelta(days=CONSENT_TTL_DAYS)
    consent.save(update_fields=["token_hash", "expires_at"])

    consent_url = f"{settings.FRONTEND_URL.rstrip('/')}/parent-consent?token={raw_token}"
    send_mail(
        subject="Autorisation parentale requise — TchadElan",
        message=(
            f"Bonjour {consent.parent_name},\n\n"
            f"Votre enfant {student.first_name} {student.last_name} souhaite transmettre "
            f"son dossier d'orientation à l'établissement {school.name} via TchadElan.\n"
            f"En tant que parent/tuteur d'un élève mineur, veuillez confirmer votre accord :\n"
            f"{consent_url}\n\n"
            f"Ce lien expire dans {CONSENT_TTL_DAYS} jours.\n"
            "L'équipe TchadElan"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[consent.parent_email],
        fail_silently=False,
    )


@transaction.atomic
def create_contact_request(
    *,
    student: User,
    school: School,
    program: Program | None,
    motivation_message: str,
    student_consent: bool,
    parent_name: str = "",
    parent_email: str = "",
    parent_phone: str = "",
) -> ContactRequest:
    """Crée une demande de contact en appliquant la vérification mineur/consentement."""
    if not student_consent:
        raise ContactRuleError(
            detail="Le consentement explicite de l'élève est obligatoire.",
            code="student_consent_required",
        )
    if school.status != EditorialStatus.PUBLISHED:
        raise ContactRuleError(
            detail="Cet établissement n'est pas publié.",
            code="school_not_published",
        )
    if program is not None and program.status != EditorialStatus.PUBLISHED:
        raise ContactRuleError(
            detail="Cette filière n'est pas publiée.",
            code="program_not_published",
        )

    profile = ensure_student_profile(student)
    if profile.birth_date is None:
        raise ContactRuleError(
            detail="Complétez votre date de naissance dans votre profil avant toute demande.",
            code="birth_date_required",
        )

    parental_consent: ParentalConsent | None = None
    initial_status = ContactRequestStatus.SUBMITTED

    if profile.is_minor:
        granted = ParentalConsent.objects.filter(
            student=student,
            status=ParentalConsentStatus.GRANTED,
        ).first()
        if granted is not None:
            parental_consent = granted
        else:
            resolved_name = (parent_name or profile.parent_name).strip()
            resolved_email = (parent_email or profile.parent_email).strip().lower()
            if not resolved_name or not resolved_email:
                raise ContactRuleError(
                    detail=(
                        "Pour un élève mineur, le nom et l'e-mail du parent/tuteur "
                        "sont obligatoires."
                    ),
                    code="parent_contact_required",
                )
            resolved_phone = profile.parent_phone_e164
            if parent_phone.strip():
                try:
                    resolved_phone = normalize_phone_e164(parent_phone)
                except DjangoValidationError as exc:
                    raise ContactRuleError(
                        detail="Numéro de téléphone du parent invalide.",
                        code="invalid_parent_phone",
                    ) from exc

            parental_consent = ParentalConsent(
                student=student,
                parent_name=resolved_name,
                parent_email=resolved_email,
                parent_phone_e164=resolved_phone,
                consent_version=getattr(settings, "TERMS_CURRENT_VERSION", "2026-v1"),
                status=ParentalConsentStatus.PENDING,
                token_hash=_hash_token(secrets.token_urlsafe(32)),
                expires_at=timezone.now() + timedelta(days=CONSENT_TTL_DAYS),
            )
            _send_parent_consent_email(parental_consent, student=student, school=school)
            initial_status = ContactRequestStatus.PENDING_CONSENT

    contact_req = ContactRequest.objects.create(
        student=student,
        school=school,
        program=program,
        motivation_message=motivation_message.strip(),
        student_consent_at=timezone.now(),
        parental_consent=parental_consent,
        status=initial_status,
    )
    record_audit_event(
        actor=student,
        action="contact.created",
        target_type="ContactRequest",
        target_id=str(contact_req.id),
        metadata={"status": initial_status, "is_minor": bool(profile.is_minor)},
    )
    return contact_req


@transaction.atomic
def confirm_parental_consent(
    *,
    raw_token: str,
    ip_address: str | None = None,
) -> ParentalConsent:
    """Valide l'accord parental et débloque les demandes en attente de l'élève."""
    token_hash = _hash_token(raw_token.strip())
    consent = (
        ParentalConsent.objects.select_for_update()
        .filter(token_hash=token_hash)
        .first()
    )
    if (
        consent is None
        or consent.status != ParentalConsentStatus.PENDING
        or timezone.now() >= consent.expires_at
    ):
        raise ContactRuleError(
            detail="Lien d'autorisation parentale invalide ou expiré.",
            code="invalid_consent_token",
        )

    now = timezone.now()
    consent.status = ParentalConsentStatus.GRANTED
    consent.granted_at = now
    consent.granted_ip = ip_address
    consent.save(update_fields=["status", "granted_at", "granted_ip"])

    unblocked = ContactRequest.objects.filter(
        parental_consent=consent,
        status=ContactRequestStatus.PENDING_CONSENT,
    ).update(status=ContactRequestStatus.SUBMITTED, updated_at=now)

    record_audit_event(
        actor=consent.student,
        action="contact.parental_consent_granted",
        target_type="ParentalConsent",
        target_id=str(consent.id),
        metadata={"unblocked_requests": unblocked},
    )
    logger.info("Parental consent granted id=%s unblocked=%s", consent.id, unblocked)
    return consent


@transaction.atomic
def transmit_contact_request(
    *,
    contact_request: ContactRequest,
    admin_user: User,
    admin_notes: str = "",
) -> ContactRequest:
    """Marque la demande comme transmise à l'établissement (EF-25) après contrôle mineur."""
    profile = ensure_student_profile(contact_request.student)
    if contact_request.status == ContactRequestStatus.PENDING_CONSENT or (
        profile.is_minor
        and (
            contact_request.parental_consent is None
            or contact_request.parental_consent.status != ParentalConsentStatus.GRANTED
        )
    ):
        raise ContactRuleError(
            detail="Transmission impossible sans consentement parental validé.",
            code="parental_consent_required",
        )

    if contact_request.status != ContactRequestStatus.SUBMITTED:
        raise ContactRuleError(
            detail="Seule une demande au statut 'submitted' peut être transmise.",
            code="invalid_contact_transition",
        )

    contact_request.status = ContactRequestStatus.TRANSMITTED_BY_ADMIN
    contact_request.transmitted_at = timezone.now()
    contact_request.transmitted_by = admin_user
    if admin_notes.strip():
        contact_request.admin_notes = admin_notes.strip()
    contact_request.save(
        update_fields=["status", "transmitted_at", "transmitted_by", "admin_notes", "updated_at"]
    )

    record_audit_event(
        actor=admin_user,
        action="contact.transmitted",
        target_type="ContactRequest",
        target_id=str(contact_request.id),
        metadata={"school_id": str(contact_request.school_id)},
    )
    return contact_request


@transaction.atomic
def update_contact_request_status(
    *,
    contact_request: ContactRequest,
    admin_user: User,
    new_status: str,
    admin_notes: str = "",
    confirm_school_enrollment: bool = False,
) -> ContactRequest:
    """Met à jour le statut post-transmission (in_review, accepted, enrolled, rejected)."""
    allowed_targets = {
        ContactRequestStatus.IN_REVIEW,
        ContactRequestStatus.ACCEPTED,
        ContactRequestStatus.ENROLLED,
        ContactRequestStatus.REJECTED,
    }
    if new_status not in allowed_targets:
        raise ContactRuleError(
            detail="Statut cible non autorisé.",
            code="invalid_contact_transition",
        )
    if contact_request.status in {
        ContactRequestStatus.PENDING_CONSENT,
        ContactRequestStatus.SUBMITTED,
    }:
        raise ContactRuleError(
            detail="La demande doit d'abord être transmise avant de changer son statut.",
            code="invalid_contact_transition",
        )

    old_status = contact_request.status
    contact_request.status = new_status
    if admin_notes.strip():
        contact_request.admin_notes = admin_notes.strip()
    if confirm_school_enrollment and contact_request.school_confirmed_enrollment_at is None:
        contact_request.school_confirmed_enrollment_at = timezone.now()
    contact_request.save(
        update_fields=[
            "status",
            "admin_notes",
            "school_confirmed_enrollment_at",
            "updated_at",
        ]
    )

    record_audit_event(
        actor=admin_user,
        action="contact.status_updated",
        target_type="ContactRequest",
        target_id=str(contact_request.id),
        metadata={"old_status": old_status, "new_status": new_status},
    )
    return contact_request


@transaction.atomic
def confirm_student_enrollment(*, contact_request: ContactRequest, student: User) -> ContactRequest:
    """Enregistre la confirmation d'inscription côté élève (double confirmation V2)."""
    if contact_request.status not in {
        ContactRequestStatus.ACCEPTED,
        ContactRequestStatus.ENROLLED,
    }:
        raise ContactRuleError(
            detail="L'inscription ne peut être confirmée que sur un dossier accepté.",
            code="invalid_contact_transition",
        )
    if contact_request.student_confirmed_enrollment_at is None:
        contact_request.student_confirmed_enrollment_at = timezone.now()
        contact_request.save(update_fields=["student_confirmed_enrollment_at", "updated_at"])
        record_audit_event(
            actor=student,
            action="contact.student_confirmed_enrollment",
            target_type="ContactRequest",
            target_id=str(contact_request.id),
        )
    return contact_request
