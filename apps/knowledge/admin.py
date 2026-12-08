"""Configuration Django Admin pour knowledge."""

from django.contrib import admin

from apps.knowledge.models import (
    Article,
    Career,
    GuideResource,
    PartnerContract,
    Program,
    School,
    SchoolProgram,
    SchoolSubmission,
)


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ("title", "level", "status", "confidence_level", "verified_at", "published_at")
    list_filter = ("status", "confidence_level")
    search_fields = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Career)
class CareerAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "confidence_level", "verified_at")
    list_filter = ("status", "confidence_level")
    search_fields = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("name", "country", "zone", "is_partner", "status", "verified_at")
    list_filter = ("zone", "is_partner", "status")
    search_fields = ("name", "country", "city")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(SchoolProgram)
class SchoolProgramAdmin(admin.ModelAdmin):
    list_display = ("school", "program", "tuition_fcfa", "application_deadline")


@admin.register(SchoolSubmission)
class SchoolSubmissionAdmin(admin.ModelAdmin):
    list_display = ("school_name_raw", "submitted_by_email", "status", "received_at")
    list_filter = ("status",)


@admin.register(PartnerContract)
class PartnerContractAdmin(admin.ModelAdmin):
    list_display = ("school", "commission_rate_percent", "currency", "is_active", "starts_at")
    list_filter = ("is_active",)


@admin.register(GuideResource)
class GuideResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_published", "updated_at")
    list_filter = ("category", "is_published")


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "is_published", "published_at", "author")
    list_filter = ("is_published",)
