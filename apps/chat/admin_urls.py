"""Routes admin IA & file EF-23 (/api/v1/admin/)."""

from django.urls import path

from apps.chat.views import (
    AdminReindexKnowledgeView,
    UnansweredQuestionListView,
    UnansweredQuestionUpdateView,
)

urlpatterns = [
    path(
        "unanswered-questions/",
        UnansweredQuestionListView.as_view(),
        name="admin-unanswered-list",
    ),
    path(
        "unanswered-questions/<uuid:pk>/",
        UnansweredQuestionUpdateView.as_view(),
        name="admin-unanswered-update",
    ),
    path(
        "chat/reindex/",
        AdminReindexKnowledgeView.as_view(),
        name="admin-chat-reindex",
    ),
]
