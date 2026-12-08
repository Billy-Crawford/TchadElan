"""Validateurs d'identité (téléphone E.164 Tchad/international)."""

import phonenumbers
from django.core.exceptions import ValidationError


def normalize_phone_e164(raw_phone: str, default_region: str = "TD") -> str:
    """Valide et normalise un numéro de téléphone au format E.164."""
    cleaned = raw_phone.strip()
    if not cleaned:
        raise ValidationError("Le numéro de téléphone ne peut pas être vide.")
    try:
        parsed = phonenumbers.parse(cleaned, default_region)
    except phonenumbers.NumberParseException as exc:
        raise ValidationError("Format de numéro de téléphone invalide.") from exc

    if not phonenumbers.is_valid_number(parsed):
        raise ValidationError("Ce numéro de téléphone n'est pas valide.")

    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
