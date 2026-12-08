"""Sérialiseurs DRF pour le consentement parental et les demandes de contact."""

from rest_framework import serializers

from apps.contacts.models import ContactRequest, ParentalConsent
from apps.knowledge.models import Program, School


class ParentalConsentSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = ParentalConsent
        fields = [
            "id",
            "parent_name",
            "parent_email",
            "status",
            "consent_version",
            "granted_at",
            "expires_at",
        ]
        read_only_fields = fields


class ContactRequestCreateSerializer(serializers.Serializer):
    school = serializers.PrimaryKeyRelatedField(queryset=School.objects.all())
    program = serializers.PrimaryKeyRelatedField(
        queryset=Program.objects.all(),
        required=False,
        allow_null=True,
        default=None,
    )
    motivation_message = serializers.CharField(required=False, allow_blank=True, default="")
    student_consent = serializers.BooleanField()
    parent_name = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=150
    )
    parent_email = serializers.EmailField(required=False, allow_blank=True, default="")
    parent_phone = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=20
    )


class ContactRequestStudentSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source="school.name", read_only=True)
    program_title = serializers.CharField(
        source="program.title", read_only=True, allow_null=True
    )
    parental_consent = ParentalConsentSummarySerializer(read_only=True)
    is_double_confirmed_enrolled = serializers.BooleanField(read_only=True)

    class Meta:
        model = ContactRequest
        fields = [
            "id",
            "school",
            "school_name",
            "program",
            "program_title",
            "motivation_message",
            "status",
            "student_consent_at",
            "parental_consent",
            "transmitted_at",
            "student_confirmed_enrollment_at",
            "school_confirmed_enrollment_at",
            "is_double_confirmed_enrolled",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ContactRequestAdminSerializer(ContactRequestStudentSerializer):
    student_email = serializers.EmailField(source="student.email", read_only=True)
    student_full_name = serializers.SerializerMethodField()

    class Meta(ContactRequestStudentSerializer.Meta):
        fields = [
            *ContactRequestStudentSerializer.Meta.fields,
            "student",
            "student_email",
            "student_full_name",
            "transmitted_by",
            "admin_notes",
        ]
        read_only_fields = fields

    def get_student_full_name(self, obj: ContactRequest) -> str:
        return f"{obj.student.first_name} {obj.student.last_name}".strip()


class ParentalConsentConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()


class ContactTransmitSerializer(serializers.Serializer):
    admin_notes = serializers.CharField(required=False, allow_blank=True, default="")


class ContactStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=["in_review", "accepted", "enrolled", "rejected"]
    )
    admin_notes = serializers.CharField(required=False, allow_blank=True, default="")
    confirm_school_enrollment = serializers.BooleanField(required=False, default=False)
