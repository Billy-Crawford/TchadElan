"""Configuration ASGI pour TchadElan (support streaming SSE)."""

import os

from django.core.asgi import get_asgi_application

from config.env import load_project_dotenv

load_project_dotenv()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
application = get_asgi_application()
