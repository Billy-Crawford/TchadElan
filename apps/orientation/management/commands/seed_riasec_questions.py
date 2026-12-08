"""Commande de peuplement idempotente des 18 questions RIASEC."""

from django.core.management.base import BaseCommand

from apps.orientation.models import OrientationQuestion
from apps.orientation.questions_seed import DEFAULT_RIASEC_QUESTIONS


class Command(BaseCommand):
    help = "Insère ou met à jour les 18 questions RIASEC par défaut."

    def handle(self, *args, **options) -> None:
        for order, code, text in DEFAULT_RIASEC_QUESTIONS:
            OrientationQuestion.objects.update_or_create(
                order=order,
                defaults={"code": code, "text": text, "is_active": True},
            )
        self.stdout.write(
            self.style.SUCCESS(f"{len(DEFAULT_RIASEC_QUESTIONS)} questions RIASEC synchronisées.")
        )
