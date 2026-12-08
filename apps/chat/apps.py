"""Configuration de l'app chat (Conseiller IA RAG strict & file EF-23)."""

from django.apps import AppConfig


class ChatConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.chat"
    verbose_name = "Conseiller IA (RAG Strict)"
