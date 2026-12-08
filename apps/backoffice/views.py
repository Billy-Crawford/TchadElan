"""Vues back-office pour statistiques (EF-24), journal d'audit et RBAC (EF-26)."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminRole, IsSuperAdmin
from apps.backoffice.models import AuditLog
from apps.backoffice.serializers import (
    AdminUserSummarySerializer,
    AuditLogSerializer,
    ChangeUserRoleSerializer,
    OverviewStatsSerializer,
)
from apps.backoffice.services import change_user_role, get_overview_stats


class OverviewStatsView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(
        tags=["Admin — Back-office"],
        summary="Tableau de bord statistique global (EF-24)",
        responses={200: OverviewStatsSerializer},
    )
    def get(self, request) -> Response:
        return Response(get_overview_stats(), status=status.HTTP_200_OK)


@extend_schema(
    tags=["Admin — Back-office"],
    summary="Journal d'audit des actions sensibles",
    parameters=[
        OpenApiParameter("action", str, description="Filtrer par action"),
        OpenApiParameter("target_type", str, description="Filtrer par type cible"),
    ],
)
class AuditLogListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = AuditLogSerializer

    def get_queryset(self):
        qs = AuditLog.objects.select_related("actor").all()
        action_filter = self.request.query_params.get("action", "").strip()
        if action_filter:
            qs = qs.filter(action=action_filter)
        target_type = self.request.query_params.get("target_type", "").strip()
        if target_type:
            qs = qs.filter(target_type=target_type)
        return qs


@extend_schema(
    tags=["Admin — Back-office"],
    summary="Liste des comptes utilisateurs et rôles RBAC (EF-26)",
    parameters=[OpenApiParameter("role", str, description="Filtrer par rôle")],
)
class AdminUserListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdminRole]
    serializer_class = AdminUserSummarySerializer

    def get_queryset(self):
        qs = User.objects.all()
        role = self.request.query_params.get("role", "").strip()
        if role:
            qs = qs.filter(role=role)
        return qs


class AdminUserRoleUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(
        tags=["Admin — Back-office"],
        summary="Modifier le rôle RBAC d'un compte (Super-Admin uniquement)",
        request=ChangeUserRoleSerializer,
        responses={200: AdminUserSummarySerializer},
    )
    def patch(self, request, pk) -> Response:
        target_user = get_object_or_404(User, pk=pk)
        serializer = ChangeUserRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = change_user_role(
            actor=request.user,
            target_user=target_user,
            new_role=serializer.validated_data["role"],
        )
        return Response(AdminUserSummarySerializer(updated).data, status=status.HTTP_200_OK)
