"""Logique métier d'inscription, activation e-mail et authentification."""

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

from apps.accounts.models import EmailVerificationToken, User, UserRole
from apps.accounts.validators import normalize_phone_e164
from config.email_backends import EmailDeliveryError

logger = logging.getLogger(__name__)


class AuthenticationServiceError(APIException):
    """Erreur métier explicite lors de l'authentification ou de la vérification."""

    def __init__(self, detail: str, code: str, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(detail=detail, code=code)


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_and_send_verification_token(user: User) -> str:
    """Génère un jeton à usage unique et envoie le lien d'activation par e-mail."""
    raw_token = secrets.token_urlsafe(32)
    ttl_hours = getattr(settings, "EMAIL_VERIFICATION_TTL_HOURS", 24)
    expires_at = timezone.now() + timedelta(hours=ttl_hours)

    EmailVerificationToken.objects.filter(user=user, used_at__isnull=True).update(
        used_at=timezone.now()
    )
    EmailVerificationToken.objects.create(
        user=user,
        token_hash=_hash_token(raw_token),
        expires_at=expires_at,
    )

    activation_url = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={raw_token}"
    try:
        send_mail(
            subject="Activez votre compte TchadElan",
            message=(
                f"Bonjour {user.first_name},\n\n"
                "Merci de vous être inscrit(e) sur TchadElan.\n"
                f"Cliquez sur ce lien pour activer votre adresse e-mail :\n{activation_url}\n\n"
                f"Code d'activation mobile :\n{raw_token}\n\n"
                f"Ce lien expire dans {ttl_hours} heures.\n"
                "L'équipe TchadElan"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except (EmailDeliveryError, OSError, TimeoutError) as exc:
        logger.error(
            "Verification email delivery failed for user_id=%s error_type=%s",
            user.id,
            type(exc).__name__,
        )
        raise AuthenticationServiceError(
            detail=(
                "Impossible d'envoyer l'e-mail d'activation pour le moment. "
                "Réessaie dans quelques instants."
            ),
            code="email_delivery_error",
            status_code=status.HTTP_502_BAD_GATEWAY,
        ) from None
    logger.info("Verification email dispatched for user_id=%s", user.id)
    return raw_token


@transaction.atomic
def register_student(
    *,
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    accept_terms: bool,
    phone: str | None = None,
) -> User:
    """Inscrit un élève, trace l'acceptation des CGU, crée son profil et envoie l'activation."""
    if not accept_terms:
        raise AuthenticationServiceError(
            detail="Vous devez accepter les conditions d'utilisation.",
            code="terms_required",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    phone_e164 = normalize_phone_e164(phone) if phone else None
    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        phone_e164=phone_e164,
        role=UserRole.STUDENT,
        accepted_terms_at=timezone.now(),
        accepted_terms_version=getattr(settings, "TERMS_CURRENT_VERSION", "2026-v1"),
    )

    from apps.profiles.services import ensure_student_profile

    ensure_student_profile(user)
    create_and_send_verification_token(user)
    return user


@transaction.atomic
def verify_email_token(raw_token: str) -> User:
    """Valide un jeton d'activation et active l'e-mail du compte."""
    token_hash = _hash_token(raw_token.strip())
    token = (
        EmailVerificationToken.objects.select_for_update()
        .select_related("user")
        .filter(token_hash=token_hash)
        .first()
    )
    if token is None or token.is_used or token.is_expired:
        raise AuthenticationServiceError(
            detail="Lien d'activation invalide ou expiré.",
            code="invalid_verification_token",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    now = timezone.now()
    token.used_at = now
    token.save(update_fields=["used_at"])

    user = token.user
    if user.email_verified_at is None:
        user.email_verified_at = now
        user.save(update_fields=["email_verified_at", "updated_at"])

    logger.info("Email verified for user_id=%s", user.id)
    return user


def resend_verification_email(email: str) -> None:
    """Renvoie l'activation si le compte existe et n'est pas encore activé (anti-énumération)."""
    normalized = email.strip().lower()
    user = User.objects.filter(email=normalized).first()
    if user is None or user.is_email_verified or not user.is_active:
        return
    create_and_send_verification_token(user)


def authenticate_user(*, identifier: str, password: str) -> User:
    """Authentifie par e-mail ou numéro de téléphone E.164 et vérifie l'activation."""
    cleaned = identifier.strip()
    user: User | None = None

    if "@" in cleaned:
        user = User.objects.filter(email=cleaned.lower()).first()
    else:
        try:
            phone_e164 = normalize_phone_e164(cleaned)
        except DjangoValidationError:
            phone_e164 = ""
        if phone_e164:
            user = User.objects.filter(phone_e164=phone_e164).first()

    if user is None or not user.is_active or not user.check_password(password):
        raise AuthenticationServiceError(
            detail="Identifiants invalides.",
            code="invalid_credentials",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.is_email_verified:
        raise AuthenticationServiceError(
            detail="Votre adresse e-mail n'est pas encore activée.",
            code="email_not_verified",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    return user
