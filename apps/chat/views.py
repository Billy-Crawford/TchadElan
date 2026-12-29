"""Vues API du Conseiller IA RAG (sync + SSE streaming) et de la file EF-23."""

from __future__ import annotations

import json
import logging

from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole, IsContentEditor, IsStudent
from apps.backoffice.services import record_audit_event
from apps.chat.indexing import reindex_knowledge_base
from apps.chat.models import (
    ChatConversation,
    ChatMessage,
    UnansweredQuestion,
    UnansweredStatus,
)
from apps.chat.serializers import (
    ChatAskResponseSerializer,
    ChatAskSerializer,
    ChatConversationSerializer,
    ChatMessageSerializer,
    ReindexResultSerializer,
    UnansweredQuestionSerializer,
    UnansweredUpdateSerializer,
)
from apps.chat.services import ask_counselor, ask_counselor_stream

logger = logging.getLogger(__name__)


@extend_schema(tags=["Conseiller IA (RAG)"])
class ChatConversationListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = ChatConversationSerializer

    def get_queryset(self):
        return ChatConversation.objects.filter(user=self.request.user)

    def perform_create(self, serializer) -> None:
        serializer.save(user=self.request.user)


@extend_schema(tags=["Conseiller IA (RAG)"])
class ChatConversationDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = ChatConversationSerializer

    def get_queryset(self):
        return ChatConversation.objects.filter(user=self.request.user)


@extend_schema(tags=["Conseiller IA (RAG)"], summary="Messages d'une conversation")
class ChatMessageListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsStudent]
    serializer_class = ChatMessageSerializer

    def get_queryset(self):
        conv = get_object_or_404(
            ChatConversation,
            pk=self.kwargs["pk"],
            user=self.request.user,
        )
        return ChatMessage.objects.filter(conversation=conv)


class ChatAskView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    @extend_schema(
        tags=["Conseiller IA (RAG)"],
        summary="Poser une question au conseiller d'orientation IA (RAG strict)",
        request=ChatAskSerializer,
        responses={200: ChatAskResponseSerializer},
    )
    def post(self, request, pk) -> Response:
        conversation = get_object_or_404(ChatConversation, pk=pk, user=request.user)
        serializer = ChatAskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        msg, remaining = ask_counselor(
            user=request.user,
            conversation=conversation,
            question_text=serializer.validated_data["question"],
        )
        return Response(
            {
                "message": ChatMessageSerializer(msg).data,
                "remaining_daily_quota": remaining,
            },
            status=status.HTTP_200_OK,
        )


class EventStreamRenderer(BaseRenderer):
    """Permet à DRF d'accepter `Accept: text/event-stream` sans renvoyer HTTP 406."""

    media_type = "text/event-stream"
    format = "sse"
    charset = None

    def render(self, data, accepted_media_type=None, renderer_context=None):
        if isinstance(data, (bytes, bytearray)):
            return data
        if isinstance(data, str):
            return data.encode("utf-8")
        return json.dumps(data, ensure_ascii=False).encode("utf-8")


class ChatAskStreamView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]
    renderer_classes = [EventStreamRenderer, JSONRenderer]

    @extend_schema(
        tags=["Conseiller IA (RAG)"],
        summary="Poser une question au conseiller IA avec réponse progressive SSE",
        request=ChatAskSerializer,
        responses={
            200: OpenApiResponse(description="Flux text/event-stream (delta, citations, done)")
        },
    )
    def post(self, request, pk):
        conversation = get_object_or_404(ChatConversation, pk=pk, user=request.user)
        serializer = ChatAskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        question = serializer.validated_data["question"]

        def _event_stream():
            try:
                for event_name, payload in ask_counselor_stream(
                    user=request.user,
                    conversation=conversation,
                    question_text=question,
                ):
                    yield (
                        f"event: {event_name}\n"
                        f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
                    )
            except APIException as exc:
                err_payload = {"detail": str(exc.detail), "code": exc.get_codes()}
                yield (
                    "event: error\n"
                    f"data: {json.dumps(err_payload, ensure_ascii=False)}\n\n"
                )
            except Exception:
                logger.exception("Unexpected error in SSE chat stream")
                err_payload = {
                    "detail": (
                        "Le service de conseiller IA est momentanément indisponible. "
                        "Réessaie dans quelques instants."
                    ),
                    "code": "ai_stream_error",
                }
                yield (
                    "event: error\n"
                    f"data: {json.dumps(err_payload, ensure_ascii=False)}\n\n"
                )

        response = StreamingHttpResponse(_event_stream(), content_type="text/event-stream")
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response


# --- Admin : File EF-23 & Réindexation ---


@extend_schema(
    tags=["Admin — Conseiller IA & EF-23"],
    summary="File des questions restées sans réponse (EF-23)",
    parameters=[OpenApiParameter("status", str, description="open, in_progress, resolved")],
)
class UnansweredQuestionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsContentEditor]
    serializer_class = UnansweredQuestionSerializer

    def get_queryset(self):
        qs = UnansweredQuestion.objects.all()
        status_filter = self.request.query_params.get("status", "").strip()
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs


class UnansweredQuestionUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsContentEditor]

    @extend_schema(
        tags=["Admin — Conseiller IA & EF-23"],
        summary="Mettre à jour ou clôturer une question sans réponse (EF-23)",
        request=UnansweredUpdateSerializer,
        responses={200: UnansweredQuestionSerializer},
    )
    def patch(self, request, pk) -> Response:
        item = get_object_or_404(UnansweredQuestion, pk=pk)
        serializer = UnansweredUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]
        item.status = new_status
        item.assigned_to = request.user
        item.resolution_note = serializer.validated_data.get("resolution_note", "").strip()
        if new_status == UnansweredStatus.RESOLVED:
            item.resolved_at = timezone.now()
        item.save()
        record_audit_event(
            actor=request.user,
            action="chat.unanswered_updated",
            target_type="UnansweredQuestion",
            target_id=str(item.id),
            metadata={"status": new_status},
        )
        return Response(UnansweredQuestionSerializer(item).data, status=status.HTTP_200_OK)


class AdminReindexKnowledgeView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(
        tags=["Admin — Conseiller IA & EF-23"],
        summary="Réindexer les fiches publiées (< 18 mois) dans pgvector",
        request=None,
        responses={200: ReindexResultSerializer},
    )
    def post(self, request) -> Response:
        result = reindex_knowledge_base()
        record_audit_event(
            actor=request.user,
            action="chat.reindexed_knowledge",
            target_type="KnowledgeChunk",
            metadata=result,
        )
        return Response(result, status=status.HTTP_200_OK)
