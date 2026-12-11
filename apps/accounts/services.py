"""Logique métier d'inscription, activation e-mail et authentification."""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.html import escape
from rest_framework import status
from rest_framework.exceptions import APIException

from apps.accounts.models import EmailVerificationToken, User, UserRole
from apps.accounts.validators import normalize_phone_e164
from config.email_backends import EmailDeliveryError

logger = logging.getLogger(__name__)

VERIFICATION_CODE_LENGTH = 6
MAX_VERIFICATION_ATTEMPTS = 5


class AuthenticationServiceError(APIException):
    """Erreur métier explicite lors de l'authentification ou de la vérification."""

    def __init__(self, detail: str, code: str, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(detail=detail, code=code)


def _generate_verification_code() -> str:
    return f"{secrets.randbelow(10**VERIFICATION_CODE_LENGTH):06d}"


def _hash_verification_code(user_id: uuid.UUID, raw_code: str) -> str:
    payload = f"email-verify:{user_id}:{raw_code}".encode()
    return hmac.new(
        settings.SECRET_KEY.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()


def create_and_send_verification_token(user: User) -> str:
    """Génère un code à 6 chiffres à usage unique et l'envoie par e-mail."""
    raw_code = _generate_verification_code()
    ttl_minutes = getattr(settings, "EMAIL_VERIFICATION_TTL_MINUTES", 15)
    expires_at = timezone.now() + timedelta(minutes=ttl_minutes)

    EmailVerificationToken.objects.filter(user=user, used_at__isnull=True).update(
        used_at=timezone.now()
    )
    EmailVerificationToken.objects.create(
        user=user,
        token_hash=_hash_verification_code(user.id, raw_code),
        expires_at=expires_at,
    )

    safe_first_name = escape(user.first_name)
    html_message = (
        '<div style="font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;'
        'max-width:480px;margin:0 auto;padding:24px;color:#111827;">'
        f"<p>Bonjour {safe_first_name},</p>"
        "<p>Voici ton code de vérification pour activer ton compte <strong>TchadElan</strong> :</p>"
        '<div style="background:#F2F2F7;border:1px solid #E5E5EA;border-radius:12px;'
        "padding:18px;text-align:center;font-size:32px;font-weight:700;"
        'letter-spacing:8px;color:#0B1F44;margin:20px 0;">'
        f"{raw_code}"
        "</div>"
        f"<p style=\"color:#6C6C70;font-size:14px;\">Ce code expire dans {ttl_minutes} minutes "
        f"(maximum {MAX_VERIFICATION_ATTEMPTS} essais).</p>"
        '<p style="color:#8E8E93;font-size:13px;">'
        "Si tu n'es pas à l'origine de cette demande, ignore simplement cet e-mail.</p>"
        "</div>"
    )
    try:
        send_mail(
            subject=f"{raw_code} — Ton code d'activation TchadElan",
            message=(
                f"Bonjour {user.first_name},\n\n"
                "Merci de vous être inscrit(e) sur TchadElan.\n\n"
                f"Ton code d'activation : {raw_code}\n\n"
                f"Ce code expire dans {ttl_minutes} minutes "
                f"(maximum {MAX_VERIFICATION_ATTEMPTS} essais).\n"
                "Si tu n'es pas à l'origine de cette demande, ignore simplement cet e-mail.\n\n"
                "L'équipe TchadElan"
            ),
            html_message=html_message,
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
    return raw_code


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


def verify_email_code(*, email: str, code: str) -> User:
    """Valide un code à 6 chiffres et active l'e-mail du compte (max 5 essais)."""
    normalized_email = email.strip().lower()
    clean_code = "".join(ch for ch in code.strip() if ch.isdigit())
    verified_user: User | None = None
    error: tuple[str, str] | None = None

    with transaction.atomic():
        token = (
            EmailVerificationToken.objects.select_for_update()
            .select_related("user")
            .filter(user__email=normalized_email, used_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if token is None:
            error = ("Code d'activation invalide ou expiré.", "invalid_verification_code")
        elif token.is_expired:
            token.used_at = timezone.now()
            token.save(update_fields=["used_at"])
            error = ("Ce code a expiré. Demande un nouveau code.", "verification_code_expired")
        elif token.failed_attempts >= MAX_VERIFICATION_ATTEMPTS:
            token.used_at = timezone.now()
            token.save(update_fields=["used_at"])
            error = (
                "Trop de tentatives. Demande un nouveau code.",
                "verification_attempts_exceeded",
            )
        else:
            expected_hash = _hash_verification_code(token.user_id, clean_code)
            if not hmac.compare_digest(token.token_hash, expected_hash):
                token.failed_attempts += 1
                update_fields = ["failed_attempts"]
                if token.failed_attempts >= MAX_VERIFICATION_ATTEMPTS:
                    token.used_at = timezone.now()
                    update_fields.append("used_at")
                    error = (
                        "Trop de tentatives. Demande un nouveau code.",
                        "verification_attempts_exceeded",
                    )
                else:
                    remaining = MAX_VERIFICATION_ATTEMPTS - token.failed_attempts
                    error = (
                        f"Code incorrect ({remaining} essai(s) restant(s)).",
                        "invalid_verification_code",
                    )
                token.save(update_fields=update_fields)
            else:
                now = timezone.now()
                token.used_at = now
                token.save(update_fields=["used_at"])
                user = token.user
                if user.email_verified_at is None:
                    user.email_verified_at = now
                    user.save(update_fields=["email_verified_at", "updated_at"])
                verified_user = user

    if error is not None or verified_user is None:
        detail, code_err = error or (
            "Code d'activation invalide ou expiré.",
            "invalid_verification_code",
        )
        raise AuthenticationServiceError(
            detail=detail,
            code=code_err,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    logger.info("Email verified for user_id=%s", verified_user.id)
    return verified_user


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
            detail="Activez votre compte avec le code à 6 chiffres envoyé par e-mail.",
            code="email_not_verified",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    return user
