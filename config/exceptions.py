"""Gestionnaire d'exceptions DRF enrichissant les erreurs avec un code machine."""

from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler


def api_exception_handler(exc: Exception, context: dict) -> Response | None:
    """Ajoute un champ `code` stable aux erreurs DRF pour Flutter et Next.js."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, APIException) and isinstance(response.data, dict):
        if "code" not in response.data:
            codes = exc.get_codes()
            if isinstance(codes, str):
                response.data["code"] = codes
    return response
