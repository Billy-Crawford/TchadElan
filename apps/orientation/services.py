"""Moteur de scoring RIASEC et recommandations de filières strictement neutres."""

from __future__ import annotations

import logging

from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import APIException

from apps.accounts.models import User
from apps.knowledge.models import EditorialStatus, Program
from apps.orientation.models import OrientationQuestion, OrientationSession, RiasecCode
from apps.profiles.models import MobilityPreference, StudentProfile
from apps.profiles.services import ensure_student_profile

logger = logging.getLogger(__name__)

_TOP_WEIGHTS = (30, 15, 10)
_MOBILITY_ZONE_MAP: dict[str, tuple[str, ...]] = {
    MobilityPreference.TCHAD_ONLY: ("tchad",),
    MobilityPreference.AFRICA: ("africa", "tchad"),
    MobilityPreference.EUROPE: ("europe", "africa", "tchad"),
    MobilityPreference.ANY: ("tchad", "africa", "europe"),
}


class OrientationRuleError(APIException):
    """Erreur métier sur le passage ou le calcul du test d'orientation."""

    def __init__(self, detail: str, code: str) -> None:
        self.status_code = status.HTTP_400_BAD_REQUEST
        super().__init__(detail=detail, code=code)


def compute_riasec_scores(
    answers: dict[str, int],
    questions: list[OrientationQuestion],
) -> tuple[dict[str, int], list[str]]:
    """Calcule les scores par dimension RIASEC et renvoie les 3 codes dominants."""
    if not questions:
        raise OrientationRuleError(
            detail="Aucune question active n'est configurée pour le test.",
            code="no_active_questions",
        )

    scores: dict[str, int] = {code.value: 0 for code in RiasecCode}
    for question in questions:
        key = str(question.id)
        if key not in answers:
            raise OrientationRuleError(
                detail=f"Réponse manquante pour la question {question.order}.",
                code="incomplete_answers",
            )
        value = answers[key]
        if isinstance(value, bool) or not isinstance(value, int) or not (1 <= value <= 5):
            raise OrientationRuleError(
                detail="Chaque réponse doit être un entier compris entre 1 et 5.",
                code="invalid_score",
            )
        scores[question.code] += value

    top_codes = sorted(scores.keys(), key=lambda c: (-scores[c], c))[:3]
    return scores, top_codes


def _has_documented_zone(outlets_by_zone: dict, target_zones: tuple[str, ...]) -> bool:
    for zone in target_zones:
        val = (outlets_by_zone or {}).get(zone)
        if val.strip() if isinstance(val, str) else val:
            return True
    return False


def recommend_programs_neutrally(
    *,
    top_codes: list[str],
    profile: StudentProfile | None,
    limit: int = 6,
) -> list[dict[str, object]]:
    """Classe les filières publiées uniquement sur le profil élève (zéro biais partenaire)."""
    published_programs = Program.objects.filter(status=EditorialStatus.PUBLISHED)
    preferred_zones = _MOBILITY_ZONE_MAP.get(
        profile.mobility_preference if profile else MobilityPreference.ANY,
        ("tchad", "africa", "europe"),
    )

    scored: list[tuple[int, str, dict[str, object]]] = []
    for program in published_programs:
        score = 0
        reasons: list[str] = []
        prog_codes = [str(c).upper() for c in (program.riasec_codes or [])]
        matched_riasec: list[str] = []

        for idx, code in enumerate(top_codes[:3]):
            if code in prog_codes:
                score += _TOP_WEIGHTS[idx]
                matched_riasec.append(code)
        if matched_riasec:
            reasons.append(f"Profil RIASEC compatible ({', '.join(matched_riasec)})")

        compat_series = {str(s).upper() for s in (program.compatible_series or [])}
        if profile and profile.series and profile.series.upper() in compat_series:
            score += 25
            reasons.append(f"Adaptée à ta série {profile.series}")

        if (
            profile
            and profile.budget_max_fcfa is not None
            and program.indicative_cost_min_fcfa is not None
            and profile.budget_max_fcfa >= program.indicative_cost_min_fcfa
        ):
            score += 10
            reasons.append("Compatible avec ton budget estimé")

        if _has_documented_zone(program.outlets_by_zone, preferred_zones):
            score += 10
            reasons.append("Débouchés documentés dans ta zone souhaitée")

        entry: dict[str, object] = {
            "program_id": str(program.id),
            "slug": program.slug,
            "title": program.title,
            "level": program.level,
            "match_score": min(score, 100),
            "matched_riasec": matched_riasec,
            "reasons": reasons,
            "confidence_level": program.confidence_level,
            "verified_at": program.verified_at.isoformat() if program.verified_at else None,
            "is_stale_warning": program.is_stale_warning,
        }
        scored.append((entry["match_score"], program.title.lower(), entry))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [item[2] for item in scored[:limit]]


@transaction.atomic
def submit_orientation_session(*, user: User, answers: dict[str, int]) -> OrientationSession:
    """Enregistre un test d'orientation complété et calcule les suggestions neutres."""
    questions = list(OrientationQuestion.objects.filter(is_active=True).order_by("order"))
    scores, top_codes = compute_riasec_scores(answers, questions)
    profile = ensure_student_profile(user)
    recommendations = recommend_programs_neutrally(top_codes=top_codes, profile=profile)

    session = OrientationSession.objects.create(
        user=user,
        school_year=profile.school_year,
        grade_level=profile.grade_level,
        series=profile.series,
        answers=answers,
        scores=scores,
        top_codes=top_codes,
        recommended_programs=recommendations,
    )
    logger.info("Orientation session completed user_id=%s session_id=%s", user.id, session.id)
    return session
