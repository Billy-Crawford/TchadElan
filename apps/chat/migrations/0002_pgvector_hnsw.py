"""Crée l'index HNSW pgvector sur KnowledgeChunk.embedding (PostgreSQL uniquement)."""

from django.db import migrations


def create_hnsw_index(apps, schema_editor) -> None:
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(
            "CREATE INDEX IF NOT EXISTS chat_chunk_embedding_hnsw "
            "ON chat_knowledgechunk USING hnsw (embedding vector_cosine_ops) "
            "WITH (m = 16, ef_construction = 64);"
        )


def drop_hnsw_index(apps, schema_editor) -> None:
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("DROP INDEX IF EXISTS chat_chunk_embedding_hnsw;")


class Migration(migrations.Migration):
    dependencies = [
        ("chat", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_hnsw_index, reverse_code=drop_hnsw_index),
    ]
