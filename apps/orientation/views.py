"""Vues API du test d'orientation RIASEC (EF-11, EF-15)."""

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsStudent
from apps.orientation.models import OrientationQuestion, OrientationSession
from apps.orientation.serializers import (
    OrientationQuestionSerializer,
    OrientationSessionSerializer,
    OrientationSubmitSerializer,
)
from apps.orientation.services import submit_orientation_session


@extend_schema(
    tags=["Test d'Orientation"],
    summary="Liste des questions actives du test RIASEC",
)
class OrientationQuestionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = OrientationQuestionSerializer
    pagination_class = None

    def get_queryset(self):
        return OrientationQuestion.objects.filter(is_active=True).order_by("order")


class OrientationSessionListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = OrientationSessionSerializer

    def get_queryset(self):
        return OrientationSession.objects.filter(user=self.request.user)

    @extend_schema(
        tags=["Test d'Orientation"],
        summary="Historique des tests d'orientation de l'élève (EF-15)",
    )
    def get(self, request, *args, **kwargs) -> Response:
        return super().get(request, *args, **kwargs)

    @extend_schema(
        tags=["Test d'Orientation"],
        summary="Soumettre le test RIASEC et obtenir des filières neutres (EF-11)",
        request=OrientationSubmitSerializer,
        responses={201: OrientationSessionSerializer},
    )
    def post(self, request, *args, **kwargs) -> Response:
        serializer = OrientationSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = submit_orientation_session(
            user=request.user,
            answers=serializer.validated_data["answers"],
        )
        return Response(
            OrientationSessionSerializer(session).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    tags=["Test d'Orientation"],
    summary="Détail d'une session d'orientation de l'élève",
)
class OrientationSessionDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = OrientationSessionSerializer

    def get_queryset(self):
        return OrientationSession.objects.filter(user=self.request.user)
