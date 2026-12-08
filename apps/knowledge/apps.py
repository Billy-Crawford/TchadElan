"""Configuration de l'app knowledge (base de connaissances et flux éditorial)."""

from django.apps import AppConfig


class KnowledgeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.knowledge"
    verbose_name = "Base de Connaissances & Établissements"
