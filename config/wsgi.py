"""Configuration WSGI pour TchadElan."""

import os

from django.core.wsgi import get_wsgi_application

from config.env import load_project_dotenv

load_project_dotenv()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
application = get_wsgi_application()
