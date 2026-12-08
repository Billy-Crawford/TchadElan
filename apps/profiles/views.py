"""Vues API pour consulter/mettre à jour le profil élève et ses snapshots."""

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent
from apps.profiles.models import ProfileSnapshot
from apps.profiles.serializers import ProfileSnapshotSerializer, StudentProfileSerializer
from apps.profiles.services import ensure_student_profile, update_student_profile


class MeProfileView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    @extend_schema(
        tags=["Profil Élève"],
        summary="Consulter mon profil d'orientation",
        responses={200: StudentProfileSerializer},
    )
    def get(self, request) -> Response:
        profile = ensure_student_profile(request.user)
        return Response(StudentProfileSerializer(profile).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Profil Élève"],
        summary="Mettre à jour mon profil d'orientation",
        request=StudentProfileSerializer,
        responses={200: StudentProfileSerializer},
    )
    def patch(self, request) -> Response:
        profile = ensure_student_profile(request.user)
        serializer = StudentProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_student_profile(profile, serializer.validated_data)
        return Response(StudentProfileSerializer(updated).data, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Profil Élève"],
    summary="Historique annuel de mes profils (EF-15)",
)
class MeProfileSnapshotListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = ProfileSnapshotSerializer

    def get_queryset(self):
        profile = ensure_student_profile(self.request.user)
        return ProfileSnapshot.objects.filter(profile=profile)
