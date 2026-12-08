"""Routes du module orientation (/api/v1/orientation/)."""

from django.urls import path

from apps.orientation.views import (
    OrientationQuestionListView,
    OrientationSessionDetailView,
    OrientationSessionListCreateView,
)

urlpatterns = [
    path("questions/", OrientationQuestionListView.as_view(), name="orientation-questions"),
    path("sessions/", OrientationSessionListCreateView.as_view(), name="orientation-sessions"),
    path(
        "sessions/<uuid:pk>/",
        OrientationSessionDetailView.as_view(),
        name="orientation-session-detail",
    ),
]
