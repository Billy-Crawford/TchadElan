"""Sérialiseurs DRF pour le chat RAG, les conversations et la file EF-23."""

from rest_framework import serializers

from apps.chat.models import (
    ChatConversation,
    ChatMessage,
    UnansweredQuestion,
    UnansweredStatus,
)


class ChatConversationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatConversation
        fields = ["id", "title", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = [
            "id",
            "role",
            "content",
            "citations",
            "is_refusal",
            "flagged_distress",
            "max_similarity",
            "latency_ms",
            "created_at",
        ]
        read_only_fields = fields


class ChatAskSerializer(serializers.Serializer):
    question = serializers.CharField(min_length=2, max_length=1200)


class ChatAskResponseSerializer(serializers.Serializer):
    message = ChatMessageSerializer()
    remaining_daily_quota = serializers.IntegerField()


class UnansweredQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnansweredQuestion
        fields = [
            "id",
            "question_text",
            "anonymous_profile_context",
            "max_similarity",
            "status",
            "assigned_to",
            "resolution_note",
            "created_at",
            "resolved_at",
        ]
        read_only_fields = [
            "id",
            "question_text",
            "anonymous_profile_context",
            "max_similarity",
            "created_at",
            "resolved_at",
        ]


class UnansweredUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=UnansweredStatus.choices)
    resolution_note = serializers.CharField(required=False, allow_blank=True, default="")


class ReindexResultSerializer(serializers.Serializer):
    indexed_chunks = serializers.IntegerField()
    deactivated_chunks = serializers.IntegerField()
