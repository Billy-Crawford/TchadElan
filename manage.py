#!/usr/bin/env python
"""Point d'entrée CLI Django pour TchadElan."""

import os
import sys

from config.env import load_project_dotenv


def main() -> None:
    load_project_dotenv()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Impossible d'importer Django. Activez l'environnement backend/.venv."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
