"""Configuration de l'app orientation (test RIASEC & recommandations neutres)."""

from django.apps import AppConfig


class OrientationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.orientation"
    verbose_name = "Test d'Orientation RIASEC"
