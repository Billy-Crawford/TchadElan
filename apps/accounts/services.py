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
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from apps.accounts.models import (
    AdminLoginChallenge,
    EmailVerificationToken,
    PasswordResetToken,
    User,
    UserRole,
)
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


ADMIN_PORTAL_ROLES = {
    UserRole.CONTENT_EDITOR,
    UserRole.ADMIN,
    UserRole.SUPER_ADMIN,
}


def _record_security_audit(
    *,
    action: str,
    target_user: User | None,
    metadata: dict | None = None,
) -> None:
    """Enregistre un événement sécurité/authentification dans le journal d'audit."""
    from apps.backoffice.services import record_audit_event

    record_audit_event(
        actor=target_user,
        action=action,
        target_type="User",
        target_id=str(target_user.id) if target_user else "unknown",
        metadata=metadata or {},
    )


def _hash_admin_2fa_code(challenge_id: uuid.UUID, raw_code: str) -> str:
    payload = f"admin-2fa:{challenge_id}:{raw_code}".encode()
    return hmac.new(
        settings.SECRET_KEY.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()


def authenticate_user(*, identifier: str, password: str) -> User:
    """Authentifie par e-mail ou téléphone E.164 avec verrouillage progressif anti brute-force."""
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

    if user is not None and user.is_locked:
        raise AuthenticationServiceError(
            detail=(
                "Compte temporairement verrouillé suite à plusieurs échecs de connexion. "
                "Réessayez dans quelques minutes."
            ),
            code="account_locked",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    if user is None or not user.is_active or not user.check_password(password):
        if user is not None and user.is_active:
            threshold = getattr(settings, "LOGIN_LOCKOUT_THRESHOLD", 5)
            lockout_minutes = getattr(settings, "LOGIN_LOCKOUT_MINUTES", 15)
            user.failed_login_attempts += 1
            update_fields = ["failed_login_attempts", "updated_at"]
            if user.failed_login_attempts >= threshold:
                user.locked_until = timezone.now() + timedelta(minutes=lockout_minutes)
                update_fields.append("locked_until")
                if user.role in ADMIN_PORTAL_ROLES:
                    _record_security_audit(
                        action="admin_account_locked",
                        target_user=user,
                        metadata={"failed_attempts": user.failed_login_attempts},
                    )
            elif user.role in ADMIN_PORTAL_ROLES:
                _record_security_audit(
                    action="admin_login_failed",
                    target_user=user,
                    metadata={"failed_attempts": user.failed_login_attempts},
                )
            user.save(update_fields=update_fields)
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

    if user.failed_login_attempts > 0 or user.locked_until is not None:
        user.failed_login_attempts = 0
        user.locked_until = None
        user.save(update_fields=["failed_login_attempts", "locked_until", "updated_at"])

    return user


def initiate_admin_2fa_login(
    *,
    identifier: str,
    password: str,
) -> tuple[AdminLoginChallenge, str]:
    """Étape 1 admin : vérifie mot de passe + rôle puis envoie un code 2FA par e-mail."""
    user = authenticate_user(identifier=identifier, password=password)
    if user.role not in ADMIN_PORTAL_ROLES:
        _record_security_audit(
            action="admin_portal_unauthorized_attempt",
            target_user=user,
            metadata={"role": user.role},
        )
        raise AuthenticationServiceError(
            detail="Identifiants invalides ou privilèges insuffisants.",
            code="forbidden_role",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    raw_code = _generate_verification_code()
    ttl_minutes = getattr(settings, "ADMIN_2FA_TTL_MINUTES", 5)
    now = timezone.now()
    expires_at = now + timedelta(minutes=ttl_minutes)

    AdminLoginChallenge.objects.filter(user=user, used_at__isnull=True).update(used_at=now)
    challenge = AdminLoginChallenge(
        id=uuid.uuid4(),
        user=user,
        expires_at=expires_at,
    )
    challenge.code_hash = _hash_admin_2fa_code(challenge.id, raw_code)
    challenge.save()

    safe_first_name = escape(user.first_name)
    html_message = (
        '<div style="font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;'
        'max-width:480px;margin:0 auto;padding:24px;color:#111827;">'
        f"<p>Bonjour {safe_first_name},</p>"
        "<p>Voici votre code de vérification à usage unique pour accéder au "
        "<strong>back-office TchadElan</strong> :</p>"
        '<div style="background:#F2F2F7;border:1px solid #E5E5EA;border-radius:12px;'
        "padding:18px;text-align:center;font-size:32px;font-weight:700;"
        'letter-spacing:8px;color:#0B1F44;margin:20px 0;">'
        f"{raw_code}"
        "</div>"
        f"<p style=\"color:#6C6C70;font-size:14px;\">Ce code expire dans {ttl_minutes} minutes "
        f"(maximum {MAX_VERIFICATION_ATTEMPTS} essais).</p>"
        '<p style="color:#8E8E93;font-size:13px;">'
        "Si vous n'êtes pas à l'origine de cette connexion, changez immédiatement "
        "votre mot de passe.</p>"
        "</div>"
    )
    try:
        send_mail(
            subject=f"{raw_code} — Code 2FA back-office TchadElan",
            message=(
                f"Bonjour {user.first_name},\n\n"
                f"Code de connexion back-office TchadElan : {raw_code}\n\n"
                f"Ce code expire dans {ttl_minutes} minutes "
                f"(maximum {MAX_VERIFICATION_ATTEMPTS} essais).\n"
                "Si vous n'êtes pas à l'origine de cette connexion, changez votre mot de passe.\n"
            ),
            html_message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except (EmailDeliveryError, OSError, TimeoutError) as exc:
        challenge.used_at = timezone.now()
        challenge.save(update_fields=["used_at"])
        logger.error(
            "Admin 2FA email delivery failed for user_id=%s error_type=%s",
            user.id,
            type(exc).__name__,
        )
        raise AuthenticationServiceError(
            detail="Impossible d'envoyer le code de vérification 2FA pour le moment.",
            code="email_delivery_error",
            status_code=status.HTTP_502_BAD_GATEWAY,
        ) from None

    _record_security_audit(
        action="admin_login_2fa_initiated",
        target_user=user,
        metadata={"challenge_id": str(challenge.id)},
    )
    return challenge, raw_code


def verify_admin_2fa_challenge(*, challenge_id: uuid.UUID, code: str) -> User:
    """Étape 2 de connexion admin : valide le code 2FA et autorise l'émission des JWT."""
    clean_code = code.strip()
    error: tuple[str, str] | None = None
    verified_user: User | None = None

    with transaction.atomic():
        challenge = (
            AdminLoginChallenge.objects.select_for_update()
            .select_related("user")
            .filter(id=challenge_id, used_at__isnull=True)
            .first()
        )
        if challenge is None:
            error = ("Code 2FA invalide ou expiré.", "invalid_2fa_code")
        elif challenge.is_expired:
            challenge.used_at = timezone.now()
            challenge.save(update_fields=["used_at"])
            error = ("Ce code 2FA a expiré. Recommencez la connexion.", "expired_2fa_code")
        elif challenge.failed_attempts >= MAX_VERIFICATION_ATTEMPTS:
            challenge.used_at = timezone.now()
            challenge.save(update_fields=["used_at"])
            error = (
                "Trop de tentatives 2FA. Recommencez la connexion.",
                "2fa_attempts_exceeded",
            )
        elif not challenge.user.is_active or challenge.user.role not in ADMIN_PORTAL_ROLES:
            challenge.used_at = timezone.now()
            challenge.save(update_fields=["used_at"])
            error = ("Accès back-office refusé.", "forbidden_role")
        else:
            expected_hash = _hash_admin_2fa_code(challenge.id, clean_code)
            if not hmac.compare_digest(challenge.code_hash, expected_hash):
                challenge.failed_attempts += 1
                update_fields = ["failed_attempts"]
                if challenge.failed_attempts >= MAX_VERIFICATION_ATTEMPTS:
                    challenge.used_at = timezone.now()
                    update_fields.append("used_at")
                    error = (
                        "Trop de tentatives 2FA. Recommencez la connexion.",
                        "2fa_attempts_exceeded",
                    )
                else:
                    remaining = MAX_VERIFICATION_ATTEMPTS - challenge.failed_attempts
                    error = (
                        f"Code 2FA incorrect ({remaining} essai(s) restant(s)).",
                        "invalid_2fa_code",
                    )
                challenge.save(update_fields=update_fields)
            else:
                challenge.used_at = timezone.now()
                challenge.save(update_fields=["used_at"])
                verified_user = challenge.user

    if error is not None or verified_user is None:
        detail, code_err = error or ("Code 2FA invalide ou expiré.", "invalid_2fa_code")
        raise AuthenticationServiceError(
            detail=detail,
            code=code_err,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    _record_security_audit(
        action="admin_login_2fa_success",
        target_user=verified_user,
        metadata={"challenge_id": str(challenge_id)},
    )
    return verified_user


def _hash_password_reset_code(user_id: uuid.UUID, raw_code: str) -> str:
    payload = f"password-reset:{user_id}:{raw_code}".encode()
    return hmac.new(
        settings.SECRET_KEY.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()


def _revoke_all_user_refresh_tokens(user: User) -> None:
    """Blackliste tous les refresh tokens JWT actifs de l'utilisateur (OWASP ASVS)."""
    for outstanding in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=outstanding)


def request_password_reset(email: str) -> None:
    """Envoie un code de réinitialisation 6 chiffres si le compte existe (anti-énumération)."""
    normalized = email.strip().lower()
    user = User.objects.filter(email=normalized, is_active=True).first()
    if user is None:
        return

    raw_code = _generate_verification_code()
    ttl_minutes = getattr(settings, "EMAIL_VERIFICATION_TTL_MINUTES", 15)
    now = timezone.now()
    expires_at = now + timedelta(minutes=ttl_minutes)

    PasswordResetToken.objects.filter(user=user, used_at__isnull=True).update(used_at=now)
    reset_token = PasswordResetToken.objects.create(
        user=user,
        code_hash=_hash_password_reset_code(user.id, raw_code),
        expires_at=expires_at,
    )

    safe_first_name = escape(user.first_name)
    html_message = (
        '<div style="font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;'
        'max-width:480px;margin:0 auto;padding:24px;color:#111827;">'
        f"<p>Bonjour {safe_first_name},</p>"
        "<p>Vous avez demandé la réinitialisation de votre mot de passe "
        "<strong>TchadElan</strong>. Voici votre code à usage unique :</p>"
        '<div style="background:#F2F2F7;border:1px solid #E5E5EA;border-radius:12px;'
        "padding:18px;text-align:center;font-size:32px;font-weight:700;"
        'letter-spacing:8px;color:#0B1F44;margin:20px 0;">'
        f"{raw_code}"
        "</div>"
        f"<p style=\"color:#6C6C70;font-size:14px;\">Ce code expire dans {ttl_minutes} minutes "
        f"(maximum {MAX_VERIFICATION_ATTEMPTS} essais).</p>"
        '<p style="color:#8E8E93;font-size:13px;">'
        "Si vous n'êtes pas à l'origine de cette demande, ignorez cet e-mail ; "
        "votre mot de passe actuel reste inchangé.</p>"
        "</div>"
    )
    try:
        send_mail(
            subject=f"{raw_code} — Réinitialisation mot de passe TchadElan",
            message=(
                f"Bonjour {user.first_name},\n\n"
                f"Votre code de réinitialisation TchadElan : {raw_code}\n\n"
                f"Ce code expire dans {ttl_minutes} minutes "
                f"(maximum {MAX_VERIFICATION_ATTEMPTS} essais).\n"
                "Si vous n'avez pas demandé cette réinitialisation, ignorez cet e-mail.\n"
            ),
            html_message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except (EmailDeliveryError, OSError, TimeoutError) as exc:
        reset_token.used_at = timezone.now()
        reset_token.save(update_fields=["used_at"])
        logger.error(
            "Password reset email delivery failed for user_id=%s error_type=%s",
            user.id,
            type(exc).__name__,
        )
        raise AuthenticationServiceError(
            detail="Impossible d'envoyer le code de réinitialisation pour le moment.",
            code="email_delivery_error",
            status_code=status.HTTP_502_BAD_GATEWAY,
        ) from None

    if user.role in ADMIN_PORTAL_ROLES:
        _record_security_audit(
            action="admin_password_reset_requested",
            target_user=user,
        )
    logger.info("Password reset email dispatched for user_id=%s", user.id)


def confirm_password_reset(*, email: str, code: str, new_password: str) -> User:
    """Vérifie le code OTP 6 chiffres, met à jour le mot de passe et révoque les sessions JWT."""
    normalized_email = email.strip().lower()
    clean_code = code.strip()
    error: tuple[str, str] | None = None
    updated_user: User | None = None

    with transaction.atomic():
        token = (
            PasswordResetToken.objects.select_for_update()
            .select_related("user")
            .filter(
                user__email=normalized_email,
                user__is_active=True,
                used_at__isnull=True,
            )
            .order_by("-created_at")
            .first()
        )
        if token is None:
            error = ("Code de réinitialisation invalide ou expiré.", "invalid_reset_code")
        elif token.is_expired:
            token.used_at = timezone.now()
            token.save(update_fields=["used_at"])
            error = (
                "Ce code a expiré. Demandez un nouveau code.",
                "reset_code_expired",
            )
        elif token.failed_attempts >= MAX_VERIFICATION_ATTEMPTS:
            token.used_at = timezone.now()
            token.save(update_fields=["used_at"])
            error = (
                "Trop de tentatives. Demandez un nouveau code.",
                "reset_attempts_exceeded",
            )
        else:
            expected_hash = _hash_password_reset_code(token.user_id, clean_code)
            if not hmac.compare_digest(token.code_hash, expected_hash):
                token.failed_attempts += 1
                update_fields = ["failed_attempts"]
                if token.failed_attempts >= MAX_VERIFICATION_ATTEMPTS:
                    token.used_at = timezone.now()
                    update_fields.append("used_at")
                    error = (
                        "Trop de tentatives. Demandez un nouveau code.",
                        "reset_attempts_exceeded",
                    )
                else:
                    remaining = MAX_VERIFICATION_ATTEMPTS - token.failed_attempts
                    error = (
                        f"Code incorrect ({remaining} essai(s) restant(s)).",
                        "invalid_reset_code",
                    )
                token.save(update_fields=update_fields)
            else:
                now = timezone.now()
                token.used_at = now
                token.save(update_fields=["used_at"])
                user = token.user
                user.set_password(new_password)
                user.failed_login_attempts = 0
                user.locked_until = None
                if user.email_verified_at is None:
                    user.email_verified_at = now
                user.save(
                    update_fields=[
                        "password",
                        "failed_login_attempts",
                        "locked_until",
                        "email_verified_at",
                        "updated_at",
                    ]
                )
                _revoke_all_user_refresh_tokens(user)
                updated_user = user

    if error is not None or updated_user is None:
        detail, code_err = error or (
            "Code de réinitialisation invalide ou expiré.",
            "invalid_reset_code",
        )
        raise AuthenticationServiceError(
            detail=detail,
            code=code_err,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if updated_user.role in ADMIN_PORTAL_ROLES:
        _record_security_audit(
            action="admin_password_reset_completed",
            target_user=updated_user,
        )
    logger.info("Password reset completed for user_id=%s", updated_user.id)
    return updated_user
