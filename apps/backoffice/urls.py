"""Routes back-office transverses (/api/v1/admin/)."""

from django.urls import path

from apps.backoffice.views import (
    AdminUserListView,
    AdminUserRoleUpdateView,
    AuditLogListView,
    OverviewStatsView,
)

urlpatterns = [
    path("stats/overview/", OverviewStatsView.as_view(), name="admin-stats-overview"),
    path("audit-logs/", AuditLogListView.as_view(), name="admin-audit-logs"),
    path("users/", AdminUserListView.as_view(), name="admin-user-list"),
    path(
        "users/<uuid:pk>/role/",
        AdminUserRoleUpdateView.as_view(),
        name="admin-user-role-update",
    ),
]
