"""Paramètres durcis pour la production (Render + NeonDB + Brevo SMTP + Cloudinary)."""

import os

from config.settings.base import *  # noqa: F403, F401
from config.settings.base import (
    ALLOWED_HOSTS,
    CSRF_TRUSTED_ORIGINS,
    EMAIL_BACKEND,
    env,
)

DEBUG = False
SECRET_KEY = env("DJANGO_SECRET_KEY")
ENABLE_API_DOCS = env.bool("ENABLE_API_DOCS", default=False)
ENABLE_DJANGO_ADMIN = env.bool("ENABLE_DJANGO_ADMIN", default=False)

# Render termine TLS sur son proxy amont avant d'appeler Uvicorn en HTTP interne.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if RENDER_EXTERNAL_HOSTNAME:
    if RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    origin = f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(origin)

BREVO_API_KEY = env("BREVO_API_KEY", default="").strip()
_smtp_user = env("EMAIL_HOST_USER", default="").strip()
if BREVO_API_KEY and EMAIL_BACKEND in {
    "django.core.mail.backends.console.EmailBackend",
    "django.core.mail.backends.smtp.EmailBackend",
}:
    EMAIL_BACKEND = "config.email_backends.BrevoApiEmailBackend"
elif _smtp_user and EMAIL_BACKEND == "django.core.mail.backends.console.EmailBackend":
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
