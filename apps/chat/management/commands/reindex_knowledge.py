"""Commande Django pour réindexer la base de connaissances dans pgvector."""

from django.core.management.base import BaseCommand

from apps.chat.indexing import reindex_knowledge_base


class Command(BaseCommand):
    help = "Réindexe les fiches publiées (< 18 mois) dans KnowledgeChunk."

    def handle(self, *args, **options) -> None:
        result = reindex_knowledge_base()
        self.stdout.write(
            self.style.SUCCESS(
                f"Indexation terminée : {result['indexed_chunks']} chunks indexés, "
                f"{result['deactivated_chunks']} désactivés."
            )
        )
