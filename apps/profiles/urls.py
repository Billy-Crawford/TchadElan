"""Routes profil élève (/api/v1/me/)."""

from django.urls import path

from apps.profiles.views import MeProfileSnapshotListView, MeProfileView

urlpatterns = [
    path("profile/", MeProfileView.as_view(), name="me-profile"),
    path(
        "profile/snapshots/",
        MeProfileSnapshotListView.as_view(),
        name="me-profile-snapshots",
    ),
]
