"""Configuration Django Admin pour orientation."""

from django.contrib import admin

from apps.orientation.models import OrientationQuestion, OrientationSession


@admin.register(OrientationQuestion)
class OrientationQuestionAdmin(admin.ModelAdmin):
    list_display = ("order", "code", "text", "is_active")
    list_filter = ("code", "is_active")
    ordering = ("order",)


@admin.register(OrientationSession)
class OrientationSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "grade_level", "series", "top_codes", "completed_at")
    list_filter = ("grade_level", "series")
    readonly_fields = ("completed_at",)
