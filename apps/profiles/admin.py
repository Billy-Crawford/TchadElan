"""Configuration Django Admin pour profiles."""

from django.contrib import admin

from apps.profiles.models import ProfileSnapshot, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "grade_level",
        "series",
        "school_year",
        "mobility_preference",
        "updated_at",
    )
    list_filter = ("grade_level", "series", "mobility_preference")
    search_fields = ("user__email", "city", "school_name")


@admin.register(ProfileSnapshot)
class ProfileSnapshotAdmin(admin.ModelAdmin):
    list_display = ("profile", "school_year", "grade_level", "series", "captured_at")
    readonly_fields = ("captured_at",)
