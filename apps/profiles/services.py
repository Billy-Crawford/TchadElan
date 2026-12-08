"""Services métier de gestion des profils élèves et snapshots."""

from __future__ import annotations

from django.db import transaction

from apps.accounts.models import User
from apps.profiles.models import ProfileSnapshot, StudentProfile

_SNAPSHOT_TRIGGER_FIELDS = ("school_year", "grade_level", "series")


def ensure_student_profile(user: User) -> StudentProfile:
    """Garantit l'existence d'un profil élève pour l'utilisateur donné."""
    profile, _ = StudentProfile.objects.get_or_create(user=user)
    return profile


@transaction.atomic
def update_student_profile(profile: StudentProfile, validated_data: dict) -> StudentProfile:
    """Met à jour le profil et archive un snapshot si classe, année ou série évolue."""
    had_academic_state = any(
        getattr(profile, field) for field in _SNAPSHOT_TRIGGER_FIELDS
    )
    academic_changed = any(
        field in validated_data and validated_data[field] != getattr(profile, field)
        for field in _SNAPSHOT_TRIGGER_FIELDS
    )

    if had_academic_state and academic_changed:
        ProfileSnapshot.objects.create(
            profile=profile,
            school_year=profile.school_year,
            grade_level=profile.grade_level,
            series=profile.series,
            strong_subjects=list(profile.strong_subjects or []),
            interests=list(profile.interests or []),
            budget_max_fcfa=profile.budget_max_fcfa,
            mobility_preference=profile.mobility_preference,
        )

    for attr, value in validated_data.items():
        setattr(profile, attr, value)
    profile.save()
    return profile
