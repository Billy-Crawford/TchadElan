"""Vues publiques (vitrine/annuaire), guides élèves et back-office éditorial."""

from __future__ import annotations

from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsContentEditor
from apps.knowledge.models import (
    Article,
    Career,
    EditorialStatus,
    GuideResource,
    Program,
    School,
    SchoolProgram,
    SchoolSubmission,
)
from apps.knowledge.serializers import (
    ArticleSerializer,
    CareerAdminSerializer,
    CareerDetailSerializer,
    CareerSummarySerializer,
    GuideResourceSerializer,
    ProgramAdminSerializer,
    ProgramDetailSerializer,
    ProgramSummarySerializer,
    SchoolAdminSerializer,
    SchoolDetailSerializer,
    SchoolProgramCreateSerializer,
    SchoolSubmissionSerializer,
    SchoolSummarySerializer,
    SubmissionReviewSerializer,
)
from apps.knowledge.services import (
    acknowledge_submission,
    publish_editorial_item,
    review_submission,
    verify_editorial_item,
)


def _filter_program_ids_by_json(qs, *, series: str | None, zone: str | None) -> list:
    ids = []
    for prog_id, compat, outlets in qs.values_list("id", "compatible_series", "outlets_by_zone"):
        if series and series.upper() not in {str(s).upper() for s in (compat or [])}:
            continue
        if zone:
            val = (outlets or {}).get(zone.lower())
            if not (val.strip() if isinstance(val, str) else val):
                continue
        ids.append(prog_id)
    return ids


# --- Endpoints Publics (EF-01, EF-02, EF-03, EF-12, EF-13) ---


@extend_schema(
    tags=["Public — Filières"],
    summary="Liste publique des filières publiées",
    parameters=[
        OpenApiParameter("q", str, description="Recherche titre ou résumé"),
        OpenApiParameter("series", str, description="Filtrer par série compatible (ex: C, D)"),
        OpenApiParameter(
            "zone", str, description="Filtrer par zone documentée (tchad, africa, europe)"
        ),
    ],
)
class PublicProgramListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = ProgramSummarySerializer

    def get_queryset(self):
        qs = Program.objects.filter(status=EditorialStatus.PUBLISHED)
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q))
        series = self.request.query_params.get("series", "").strip()
        zone = self.request.query_params.get("zone", "").strip()
        if series or zone:
            matching_ids = _filter_program_ids_by_json(qs, series=series or None, zone=zone or None)
            qs = qs.filter(id__in=matching_ids)
        return qs


@extend_schema(tags=["Public — Filières"], summary="Détail public d'une filière")
class PublicProgramDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = ProgramDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Program.objects.filter(status=EditorialStatus.PUBLISHED).prefetch_related(
            "careers",
            "school_programs__school",
        )


@extend_schema(
    tags=["Public — Métiers"],
    summary="Liste publique des métiers publiés",
    parameters=[OpenApiParameter("q", str, description="Recherche titre ou description")],
)
class PublicCareerListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = CareerSummarySerializer

    def get_queryset(self):
        qs = Career.objects.filter(status=EditorialStatus.PUBLISHED)
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        return qs


@extend_schema(tags=["Public — Métiers"], summary="Détail public d'un métier")
class PublicCareerDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = CareerDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Career.objects.filter(status=EditorialStatus.PUBLISHED).prefetch_related("programs")


@extend_schema(
    tags=["Public — Établissements"],
    summary="Annuaire public neutre des établissements (partenaires ou non)",
    parameters=[
        OpenApiParameter("q", str, description="Recherche nom, ville ou pays"),
        OpenApiParameter("zone", str, description="tchad, africa, europe"),
        OpenApiParameter("country", str, description="Filtrer par pays"),
        OpenApiParameter("is_partner", bool, description="Filtrer partenaires uniquement"),
    ],
)
class PublicSchoolListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = SchoolSummarySerializer

    def get_queryset(self):
        qs = School.objects.filter(status=EditorialStatus.PUBLISHED).order_by("name")
        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(city__icontains=q) | Q(country__icontains=q))
        zone = self.request.query_params.get("zone", "").strip()
        if zone:
            qs = qs.filter(zone=zone)
        country = self.request.query_params.get("country", "").strip()
        if country:
            qs = qs.filter(country__iexact=country)
        is_partner = self.request.query_params.get("is_partner")
        if is_partner in {"true", "false"}:
            qs = qs.filter(is_partner=(is_partner == "true"))
        return qs


@extend_schema(tags=["Public — Établissements"], summary="Détail public d'un établissement")
class PublicSchoolDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = SchoolDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return School.objects.filter(status=EditorialStatus.PUBLISHED).prefetch_related(
            "school_programs__program"
        )


@extend_schema(tags=["Public — Actualités"], summary="Liste publique des actualités")
class PublicArticleListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = ArticleSerializer

    def get_queryset(self):
        return Article.objects.filter(is_published=True)


@extend_schema(tags=["Public — Actualités"], summary="Détail public d'une actualité")
class PublicArticleDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = ArticleSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Article.objects.filter(is_published=True)


# --- Guides Élèves (EF-17) ---


@extend_schema(tags=["Guides Dossier (EF-17)"], summary="Liste des guides de candidature")
class GuideResourceListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GuideResourceSerializer

    def get_queryset(self):
        qs = GuideResource.objects.filter(is_published=True)
        category = self.request.query_params.get("category", "").strip()
        if category:
            qs = qs.filter(category=category)
        return qs


@extend_schema(tags=["Guides Dossier (EF-17)"], summary="Détail d'un guide de candidature")
class GuideResourceDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = GuideResourceSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return GuideResource.objects.filter(is_published=True)


# --- Back-office Éditorial (EF-20, EF-21, EF-22) ---


class EditorialWorkflowMixin:
    """Ajoute les actions /verify/ et /publish/ sur les ViewSets éditoriaux."""

    @extend_schema(summary="Marquer la fiche comme vérifiée (draft -> verified)", request=None)
    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None) -> Response:
        obj = self.get_object()
        verify_editorial_item(obj, request.user)
        return Response(self.get_serializer(obj).data, status=status.HTTP_200_OK)

    @extend_schema(summary="Publier une fiche vérifiée (verified -> published)", request=None)
    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None) -> Response:
        obj = self.get_object()
        publish_editorial_item(obj, request.user)
        return Response(self.get_serializer(obj).data, status=status.HTTP_200_OK)


@extend_schema(tags=["Admin — Connaissances"])
class ProgramAdminViewSet(EditorialWorkflowMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsContentEditor]
    serializer_class = ProgramAdminSerializer
    queryset = Program.objects.all()


@extend_schema(tags=["Admin — Connaissances"])
class CareerAdminViewSet(EditorialWorkflowMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsContentEditor]
    serializer_class = CareerAdminSerializer
    queryset = Career.objects.prefetch_related("programs").all()


@extend_schema(tags=["Admin — Connaissances"])
class SchoolAdminViewSet(EditorialWorkflowMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsContentEditor]
    serializer_class = SchoolAdminSerializer
    queryset = School.objects.all()

    @extend_schema(
        summary="Associer une filière à cet établissement",
        request=SchoolProgramCreateSerializer,
        responses={201: SchoolProgramCreateSerializer},
    )
    @action(detail=True, methods=["post"], url_path="programs")
    def link_program(self, request, pk=None) -> Response:
        school = self.get_object()
        serializer = SchoolProgramCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        link, _ = SchoolProgram.objects.update_or_create(
            school=school,
            program=serializer.validated_data["program"],
            defaults={
                "tuition_fcfa": serializer.validated_data.get("tuition_fcfa"),
                "admission_notes": serializer.validated_data.get("admission_notes", ""),
                "application_deadline": serializer.validated_data.get("application_deadline"),
            },
        )
        return Response(
            SchoolProgramCreateSerializer(link).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["Admin — Connaissances"])
class SchoolSubmissionAdminViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsContentEditor]
    serializer_class = SchoolSubmissionSerializer
    queryset = SchoolSubmission.objects.select_related("school", "reviewed_by").all()

    @extend_schema(summary="Envoyer l'accusé de réception (EF-22)", request=None)
    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None) -> Response:
        submission = acknowledge_submission(self.get_object(), request.user)
        return Response(self.get_serializer(submission).data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Valider ou refuser une soumission d'établissement",
        request=SubmissionReviewSerializer,
        responses={200: SchoolSubmissionSerializer},
    )
    @action(detail=True, methods=["post"])
    def review(self, request, pk=None) -> Response:
        serializer = SubmissionReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        submission = review_submission(
            self.get_object(),
            request.user,
            new_status=serializer.validated_data["status"],
            notes=serializer.validated_data.get("review_notes", ""),
        )
        return Response(self.get_serializer(submission).data, status=status.HTTP_200_OK)


@extend_schema(tags=["Admin — Connaissances"])
class GuideResourceAdminViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsContentEditor]
    serializer_class = GuideResourceSerializer
    queryset = GuideResource.objects.all()


@extend_schema(tags=["Admin — Connaissances"])
class ArticleAdminViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsContentEditor]
    serializer_class = ArticleSerializer
    queryset = Article.objects.all()

    def perform_create(self, serializer) -> None:
        is_published = serializer.validated_data.get("is_published", False)
        published_at = serializer.validated_data.get("published_at")
        if is_published and published_at is None:
            published_at = timezone.now()
        serializer.save(author=self.request.user, published_at=published_at)
