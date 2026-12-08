"""Configuration de l'app backoffice (audit, statistiques EF-24, RBAC EF-26)."""

from django.apps import AppConfig


class BackofficeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.backoffice"
    verbose_name = "Back-office & Audit"
