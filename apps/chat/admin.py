"""Configuration Django Admin pour chat."""

from django.contrib import admin

from apps.chat.models import (
    ChatConversation,
    ChatMessage,
    DailyChatUsage,
    KnowledgeChunk,
    UnansweredQuestion,
)


@admin.register(KnowledgeChunk)
class KnowledgeChunkAdmin(admin.ModelAdmin):
    list_display = ("entity_type", "entity_slug", "zone", "verified_at", "is_active")
    list_filter = ("entity_type", "zone", "is_active")
    search_fields = ("entity_slug", "source_title", "content")


@admin.register(ChatConversation)
class ChatConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "title", "updated_at")


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "role", "is_refusal", "flagged_distress", "created_at")
    list_filter = ("role", "is_refusal", "flagged_distress")


@admin.register(UnansweredQuestion)
class UnansweredQuestionAdmin(admin.ModelAdmin):
    list_display = ("question_text", "status", "max_similarity", "created_at")
    list_filter = ("status",)


@admin.register(DailyChatUsage)
class DailyChatUsageAdmin(admin.ModelAdmin):
    list_display = ("user", "usage_date", "message_count")
