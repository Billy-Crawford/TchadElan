"""Vues transverses de santé et statut API."""

from django.db import connection
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckSerializer(serializers.Serializer):
    status = serializers.CharField()
    database = serializers.CharField()
    version = serializers.CharField()


class HealthCheckView(APIView):
    """Vérifie la disponibilité de l'API et de la base de données."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        tags=["Système"],
        summary="Vérification de santé de l'API",
        responses={200: HealthCheckSerializer, 503: OpenApiResponse(description="DB indisponible")},
    )
    def get(self, request) -> Response:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            db_status = "ok"
            http_status = status.HTTP_200_OK
            overall = "ok"
        except Exception:
            db_status = "error"
            http_status = status.HTTP_503_SERVICE_UNAVAILABLE
            overall = "degraded"

        return Response(
            {"status": overall, "database": db_status, "version": "1.0.0"},
            status=http_status,
        )
