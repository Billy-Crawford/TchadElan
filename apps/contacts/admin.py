"""Configuration Django Admin pour contacts."""

from django.contrib import admin

from apps.contacts.models import ContactRequest, ParentalConsent


@admin.register(ParentalConsent)
class ParentalConsentAdmin(admin.ModelAdmin):
    list_display = ("student", "parent_email", "status", "granted_at", "expires_at")
    list_filter = ("status",)
    readonly_fields = ("token_hash", "granted_at", "granted_ip", "created_at")


@admin.register(ContactRequest)
class ContactRequestAdmin(admin.ModelAdmin):
    list_display = ("student", "school", "program", "status", "transmitted_at", "created_at")
    list_filter = ("status",)
