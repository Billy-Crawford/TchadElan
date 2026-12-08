"""Configuration de l'app contacts (consentement mineurs et mise en relation)."""

from django.apps import AppConfig


class ContactsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.contacts"
    verbose_name = "Consentements & Demandes de Contact"
