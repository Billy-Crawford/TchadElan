"""Sérialiseurs DRF pour l'audit, les statistiques et la gestion RBAC."""

from rest_framework import serializers

from apps.accounts.models import User, UserRole
from apps.backoffice.models import AuditLog


class OverviewStatsSerializer(serializers.Serializer):
    students_registered = serializers.IntegerField()
    students_email_verified = serializers.IntegerField()
    students_completed_orientation_test = serializers.IntegerField()
    orientation_completion_rate_percent = serializers.FloatField()
    orientation_sessions_total = serializers.IntegerField()
    published_programs_count = serializers.IntegerField()
    published_careers_count = serializers.IntegerField()
    published_schools_count = serializers.IntegerField()
    partner_schools_count = serializers.IntegerField()
    stale_programs_count = serializers.IntegerField()
    contact_requests_total = serializers.IntegerField()
    contact_requests_transmitted = serializers.IntegerField()
    contact_requests_by_status = serializers.DictField(child=serializers.IntegerField())
    pending_school_submissions = serializers.IntegerField()
    chat_questions_total = serializers.IntegerField()
    chat_refusals_total = serializers.IntegerField()
    unanswered_questions_open = serializers.IntegerField()
    chat_estimated_cost_usd_total = serializers.CharField()


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True, allow_null=True)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "action",
            "target_type",
            "target_id",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields


class AdminUserSummarySerializer(serializers.ModelSerializer):
    is_email_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "phone_e164",
            "first_name",
            "last_name",
            "role",
            "is_active",
            "is_email_verified",
            "created_at",
        ]
        read_only_fields = fields


class ChangeUserRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=UserRole.choices)
