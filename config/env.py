"""Chargement centralisé du fichier .env local sans écraser l'environnement shell."""

from pathlib import Path

import environ


def load_project_dotenv() -> None:
    """Charge backend/.env s'il existe (sans écraser les variables déjà définies)."""
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if env_file.exists():
        environ.Env.read_env(env_file)
