"""Routes élève du Conseiller IA (/api/v1/chat/)."""

from django.urls import path

from apps.chat.views import (
    ChatAskStreamView,
    ChatAskView,
    ChatConversationDetailView,
    ChatConversationListCreateView,
    ChatMessageListView,
)

urlpatterns = [
    path(
        "conversations/",
        ChatConversationListCreateView.as_view(),
        name="chat-conversation-list-create",
    ),
    path(
        "conversations/<uuid:pk>/",
        ChatConversationDetailView.as_view(),
        name="chat-conversation-detail",
    ),
    path(
        "conversations/<uuid:pk>/messages/",
        ChatMessageListView.as_view(),
        name="chat-message-list",
    ),
    path("conversations/<uuid:pk>/ask/", ChatAskView.as_view(), name="chat-ask"),
    path(
        "conversations/<uuid:pk>/ask-stream/",
        ChatAskStreamView.as_view(),
        name="chat-ask-stream",
    ),
]
