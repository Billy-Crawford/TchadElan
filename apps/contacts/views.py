"""Vues API pour les demandes de contact, le consentement parental et le journal EF-25."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole, IsStudent
from apps.contacts.models import ContactRequest
from apps.contacts.serializers import (
    ContactRequestAdminSerializer,
    ContactRequestCreateSerializer,
    ContactRequestStudentSerializer,
    ContactStatusUpdateSerializer,
    ContactTransmitSerializer,
    ParentalConsentConfirmSerializer,
    ParentalConsentSummarySerializer,
)
from apps.contacts.services import (
    confirm_parental_consent,
    confirm_student_enrollment,
    create_contact_request,
    transmit_contact_request,
    update_contact_request_status,
)


def _client_ip(request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        # Utiliser l'entrée la plus à droite (ajoutée par le proxy de confiance Render)
        # afin d'empêcher l'usurpation d'IP via un en-tête X-Forwarded-For forgé par le client.
        parts = [part.strip() for part in forwarded.split(",") if part.strip()]
        if parts:
            return parts[-1]
    return request.META.get("REMOTE_ADDR")


class StudentContactRequestListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = ContactRequestStudentSerializer

    def get_queryset(self):
        return ContactRequest.objects.filter(student=self.request.user).select_related(
            "school",
            "program",
            "parental_consent",
        )

    @extend_schema(
        tags=["Demandes de Contact (EF-16)"],
        summary="Liste des demandes de contact de l'élève connecté",
    )
    def get(self, request, *args, **kwargs) -> Response:
        return super().get(request, *args, **kwargs)

    @extend_schema(
        tags=["Demandes de Contact (EF-16)"],
        summary="Créer une demande de contact (consentement mineur vérifié)",
        request=ContactRequestCreateSerializer,
        responses={201: ContactRequestStudentSerializer},
    )
    def post(self, request, *args, **kwargs) -> Response:
        serializer = ContactRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        contact_req = create_contact_request(
            student=request.user,
            school=data["school"],
            program=data.get("program"),
            motivation_message=data.get("motivation_message", ""),
            student_consent=data["student_consent"],
            parent_name=data.get("parent_name", ""),
            parent_email=data.get("parent_email", ""),
            parent_phone=data.get("parent_phone", ""),
        )
        return Response(
            ContactRequestStudentSerializer(contact_req).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    tags=["Demandes de Contact (EF-16)"],
    summary="Détail d'une demande de contact de l'élève",
)
class StudentContactRequestDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = ContactRequestStudentSerializer

    def get_queryset(self):
        return ContactRequest.objects.filter(student=self.request.user).select_related(
            "school",
            "program",
            "parental_consent",
        )


class StudentConfirmEnrollmentView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    @extend_schema(
        tags=["Demandes de Contact (EF-16)"],
        summary="Confirmer son inscription effective dans l'établissement",
        request=None,
        responses={200: ContactRequestStudentSerializer},
    )
    def post(self, request, pk) -> Response:
        contact_req = get_object_or_404(ContactRequest, pk=pk, student=request.user)
        updated = confirm_student_enrollment(contact_request=contact_req, student=request.user)
        return Response(ContactRequestStudentSerializer(updated).data, status=status.HTTP_200_OK)


class ParentalConsentConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    @extend_schema(
        tags=["Consentement Parental"],
        summary="Confirmer le consentement parental via le lien reçu par e-mail",
        request=ParentalConsentConfirmSerializer,
        responses={200: ParentalConsentSummarySerializer},
    )
    def post(self, request) -> Response:
        serializer = ParentalConsentConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        consent = confirm_parental_consent(
            raw_token=serializer.validated_data["token"],
            ip_address=_client_ip(request),
        )
        return Response(ParentalConsentSummarySerializer(consent).data, status=status.HTTP_200_OK)


# --- Journal Admin EF-25 ---


@extend_schema(
    tags=["Admin — Demandes de Contact (EF-25)"],
    summary="Journal des demandes de contact à transmettre aux établissements",
    parameters=[OpenApiParameter("status", str, description="Filtrer par statut")],
)
class AdminContactRequestListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = ContactRequestAdminSerializer

    def get_queryset(self):
        qs = ContactRequest.objects.select_related(
            "student",
            "school",
            "program",
            "parental_consent",
            "transmitted_by",
        ).all()
        status_filter = self.request.query_params.get("status", "").strip()
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs


@extend_schema(
    tags=["Admin — Demandes de Contact (EF-25)"],
    summary="Détail admin d'une demande de contact",
)
class AdminContactRequestDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = ContactRequestAdminSerializer

    def get_queryset(self):
        return ContactRequest.objects.select_related(
            "student",
            "school",
            "program",
            "parental_consent",
            "transmitted_by",
        ).all()


class AdminContactTransmitView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(
        tags=["Admin — Demandes de Contact (EF-25)"],
        summary="Marquer comme transmise à l'établissement (bloqué si mineur sans accord)",
        request=ContactTransmitSerializer,
        responses={200: ContactRequestAdminSerializer},
    )
    def post(self, request, pk) -> Response:
        contact_req = get_object_or_404(ContactRequest, pk=pk)
        serializer = ContactTransmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = transmit_contact_request(
            contact_request=contact_req,
            admin_user=request.user,
            admin_notes=serializer.validated_data.get("admin_notes", ""),
        )
        return Response(ContactRequestAdminSerializer(updated).data, status=status.HTTP_200_OK)


class AdminContactStatusUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(
        tags=["Admin — Demandes de Contact (EF-25)"],
        summary="Mettre à jour le statut post-transmission d'une demande",
        request=ContactStatusUpdateSerializer,
        responses={200: ContactRequestAdminSerializer},
    )
    def post(self, request, pk) -> Response:
        contact_req = get_object_or_404(ContactRequest, pk=pk)
        serializer = ContactStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        updated = update_contact_request_status(
            contact_request=contact_req,
            admin_user=request.user,
            new_status=data["status"],
            admin_notes=data.get("admin_notes", ""),
            confirm_school_enrollment=data.get("confirm_school_enrollment", False),
        )
        return Response(ContactRequestAdminSerializer(updated).data, status=status.HTTP_200_OK)
