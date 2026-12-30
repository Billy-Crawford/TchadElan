"""Paramètres Django communs à tous les environnements."""

import os
from datetime import timedelta
from pathlib import Path

import cloudinary
import environ

BASE_DIR = Path(__file__).resolve().parents[2]

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, ["http://localhost:3000", "http://127.0.0.1:3000"]),
    EMAIL_VERIFICATION_TTL_HOURS=(int, 24),
    EMAIL_VERIFICATION_TTL_MINUTES=(int, 15),
    TERMS_CURRENT_VERSION=(str, "2026-v1"),
)

env_file = BASE_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(env_file)

SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-insecure-key-change-me")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Tiers
    "cloudinary",
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    # Apps TchadElan
    "apps.accounts",
    "apps.profiles",
    "apps.knowledge",
    "apps.orientation",
    "apps.backoffice",
    "apps.contacts",
    "apps.chat",
]

MIDDLEWARE = [
    "config.logging.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
ASGI_APPLICATION = "config.asgi.application"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        **env.db(
            "DATABASE_URL",
            default="postgres://tchadelan:tchadelan@localhost:5432/tchadelan",
        ),
        "CONN_MAX_AGE": env.int("DB_CONN_MAX_AGE", default=0),
        "CONN_HEALTH_CHECKS": True,
    }
}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Ndjamena"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# E-mail (Mailpit en dev, Brevo API HTTPS v3 en prod — ports SMTP bloqués sur Render Free)
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=1025)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=False)
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
EMAIL_TIMEOUT = env.int("EMAIL_TIMEOUT", default=15)
BREVO_API_KEY = env("BREVO_API_KEY", default="")
BREVO_API_URL = env("BREVO_API_URL", default="https://api.brevo.com/v3/smtp/email")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="no-reply@tchadelan.td")
FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:3000")

# Stockage statique (WhiteNoise) & médias (Cloudinary si configuré)
CLOUDINARY_FOLDER = env("CLOUDINARY_FOLDER", default="tchadelan")
_cloud_name = env("CLOUDINARY_CLOUD_NAME", default="").strip()
_cloud_key = env("CLOUDINARY_API_KEY", default="").strip()
_cloud_secret = env("CLOUDINARY_API_SECRET", default="").strip()
if _cloud_name and _cloud_key and _cloud_secret:
    cloudinary.config(
        cloud_name=_cloud_name,
        api_key=_cloud_key,
        api_secret=_cloud_secret,
        secure=True,
    )
elif os.environ.get("CLOUDINARY_URL", "").strip():
    cloudinary.config(secure=True)

_use_cloudinary = bool(
    os.environ.get("CLOUDINARY_URL", "").strip()
    or (_cloud_name and _cloud_key and _cloud_secret)
)
STORAGES = {
    "default": {
        "BACKEND": (
            "config.storage.CloudinaryMediaStorage"
            if _use_cloudinary
            else "django.core.files.storage.FileSystemStorage"
        ),
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

# Règles métier & sécurité TchadElan
TERMS_CURRENT_VERSION = env("TERMS_CURRENT_VERSION")
EMAIL_VERIFICATION_TTL_HOURS = env("EMAIL_VERIFICATION_TTL_HOURS")
EMAIL_VERIFICATION_TTL_MINUTES = env("EMAIL_VERIFICATION_TTL_MINUTES")
ADMIN_2FA_TTL_MINUTES = env.int("ADMIN_2FA_TTL_MINUTES", default=5)
LOGIN_LOCKOUT_THRESHOLD = env.int("LOGIN_LOCKOUT_THRESHOLD", default=5)
LOGIN_LOCKOUT_MINUTES = env.int("LOGIN_LOCKOUT_MINUTES", default=15)
ENABLE_API_DOCS = env.bool("ENABLE_API_DOCS", default=DEBUG)
ENABLE_DJANGO_ADMIN = env.bool("ENABLE_DJANGO_ADMIN", default=DEBUG)

# IA / RAG Strict (Conseiller d'orientation)
LLM_PROVIDER = env("LLM_PROVIDER", default="mock")
GEMINI_API_KEY = env("GEMINI_API_KEY", default="")
GEMINI_CHAT_MODEL = env("GEMINI_CHAT_MODEL", default="gemini-3.5-flash-lite")
GEMINI_EMBEDDING_MODEL = env("GEMINI_EMBEDDING_MODEL", default="gemini-embedding-001")
RAG_EMBEDDING_DIM = 768
RAG_SIMILARITY_THRESHOLD = env.float("RAG_SIMILARITY_THRESHOLD", default=0.56)
CHAT_DAILY_MESSAGE_LIMIT = env.int("CHAT_DAILY_MESSAGE_LIMIT", default=20)

# DRF & JWT
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "config.exceptions.api_exception_handler",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/min",
        "user": "120/min",
        "auth": "10/min",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "TchadElan API",
    "DESCRIPTION": "API d'orientation scolaire et professionnelle pour les lycéens tchadiens.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "EditorialStatusEnum": "apps.knowledge.models.EditorialStatus",
        "SubmissionStatusEnum": "apps.knowledge.models.SubmissionStatus",
        "ParentalConsentStatusEnum": "apps.contacts.models.ParentalConsentStatus",
        "ContactRequestStatusEnum": "apps.contacts.models.ContactRequestStatus",
        "UnansweredStatusEnum": "apps.chat.models.UnansweredStatus",
        "UserRoleEnum": "apps.accounts.models.UserRole",
        "MessageRoleEnum": "apps.chat.models.MessageRole",
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {"()": "config.logging.JSONFormatter"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "json"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}
