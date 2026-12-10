"""Backend e-mail HTTPS via l'API transactionnelle Brevo v3 (Render Free bloque SMTP)."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from email.utils import parseaddr
from typing import Any

from django.conf import settings
from django.core.mail import EmailMessage, EmailMultiAlternatives
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class EmailDeliveryError(RuntimeError):
    """Erreur sûre lors de l'envoi d'e-mail via API HTTP sans fuite de clé."""


def _parse_address(raw: str) -> dict[str, str]:
    name, addr = parseaddr((raw or "").strip())
    if not addr:
        raise EmailDeliveryError("Invalid email address.")
    if name:
        return {"name": name, "email": addr}
    return {"email": addr}


class BrevoApiEmailBackend(BaseEmailBackend):
    """Envoie les e-mails Django via POST HTTPS https://api.brevo.com/v3/smtp/email."""

    def __init__(
        self,
        fail_silently: bool = False,
        *,
        api_key: str | None = None,
        api_url: str | None = None,
        timeout: int | float | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.api_key = (
            api_key if api_key is not None else getattr(settings, "BREVO_API_KEY", "")
        ).strip()
        self.api_url = (
            api_url
            if api_url is not None
            else getattr(settings, "BREVO_API_URL", "https://api.brevo.com/v3/smtp/email")
        ).strip()
        self.timeout = timeout if timeout is not None else getattr(settings, "EMAIL_TIMEOUT", 15)

    def _build_payload(self, message: EmailMessage) -> dict[str, Any]:
        sender_raw = message.from_email or getattr(settings, "DEFAULT_FROM_EMAIL", "")
        payload: dict[str, Any] = {
            "sender": _parse_address(sender_raw),
            "to": [_parse_address(addr) for addr in message.to],
            "subject": message.subject or "",
        }
        if message.cc:
            payload["cc"] = [_parse_address(addr) for addr in message.cc]
        if message.bcc:
            payload["bcc"] = [_parse_address(addr) for addr in message.bcc]
        if message.reply_to:
            payload["replyTo"] = _parse_address(message.reply_to[0])

        html_content: str | None = None
        if isinstance(message, EmailMultiAlternatives):
            for content, mimetype in message.alternatives:
                if mimetype == "text/html" and content:
                    html_content = str(content)
                    break

        if message.content_subtype == "html":
            payload["htmlContent"] = str(message.body or "")
        else:
            payload["textContent"] = str(message.body or "")
            if html_content:
                payload["htmlContent"] = html_content

        return payload

    def send_messages(self, email_messages: list[EmailMessage]) -> int:
        if not email_messages:
            return 0
        if not self.api_key:
            if self.fail_silently:
                return 0
            raise EmailDeliveryError("BREVO_API_KEY is not configured.")

        sent_count = 0
        for message in email_messages:
            if not message.to:
                continue

            payload = self._build_payload(message)
            body_bytes = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url=self.api_url,
                data=body_bytes,
                method="POST",
                headers={
                    "accept": "application/json",
                    "content-type": "application/json",
                    "api-key": self.api_key,
                },
            )

            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    status_code = getattr(resp, "status", 200)
                    logger.info("Brevo API email dispatched status=%s", status_code)
                    sent_count += 1
            except urllib.error.HTTPError as exc:
                logger.warning(
                    "Brevo API delivery failed status=%s reason=%s",
                    exc.code,
                    exc.reason,
                )
                if not self.fail_silently:
                    raise EmailDeliveryError("Brevo API email delivery failed.") from None
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                logger.warning(
                    "Brevo API delivery failed status=network error_type=%s",
                    type(exc).__name__,
                )
                if not self.fail_silently:
                    raise EmailDeliveryError("Brevo API email delivery failed.") from None

        return sent_count
