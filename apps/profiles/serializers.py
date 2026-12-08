"""Sérialiseurs DRF pour le profil élève et ses snapshots."""

from __future__ import annotations

from datetime import date

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from apps.accounts.validators import normalize_phone_e164
from apps.profiles.models import ProfileSnapshot, StudentProfile


class StudentProfileSerializer(serializers.ModelSerializer):
    is_minor = serializers.BooleanField(read_only=True, allow_null=True)
    completion_percentage = serializers.IntegerField(read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            "id",
            "birth_date",
            "is_minor",
            "completion_percentage",
            "school_year",
            "school_name",
            "city",
            "grade_level",
            "series",
            "strong_subjects",
            "interests",
            "budget_min_fcfa",
            "budget_max_fcfa",
            "mobility_preference",
            "parent_name",
            "parent_phone_e164",
            "parent_email",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "is_minor", "completion_percentage", "created_at", "updated_at"]

    def validate_birth_date(self, value: date | None) -> date | None:
        if value is not None and value > timezone.localdate():
            raise serializers.ValidationError("La date de naissance ne peut pas être future.")
        return value

    def validate_parent_phone_e164(self, value: str) -> str:
        if not value or not value.strip():
            return ""
        try:
            return normalize_phone_e164(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc

    def _validate_string_list(self, value: object, field_label: str) -> list[str]:
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise serializers.ValidationError(
                f"{field_label} doit être une liste de chaînes de caractères."
            )
        return [item.strip() for item in value if item.strip()]

    def validate_strong_subjects(self, value: object) -> list[str]:
        return self._validate_string_list(value, "strong_subjects")

    def validate_interests(self, value: object) -> list[str]:
        return self._validate_string_list(value, "interests")

    def validate(self, attrs: dict) -> dict:
        instance: StudentProfile | None = getattr(self, "instance", None)
        budget_min = attrs.get(
            "budget_min_fcfa",
            instance.budget_min_fcfa if instance else None,
        )
        budget_max = attrs.get(
            "budget_max_fcfa",
            instance.budget_max_fcfa if instance else None,
        )
        if budget_min is not None and budget_max is not None and budget_min > budget_max:
            raise serializers.ValidationError(
                {"budget_max_fcfa": "Le budget maximum doit être supérieur ou égal au minimum."}
            )
        return attrs


class ProfileSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfileSnapshot
        fields = [
            "id",
            "school_year",
            "grade_level",
            "series",
            "strong_subjects",
            "interests",
            "budget_max_fcfa",
            "mobility_preference",
            "captured_at",
        ]
        read_only_fields = fields
