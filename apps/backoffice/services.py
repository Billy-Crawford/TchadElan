"""Services d'audit, de statistiques globales (EF-24) et de gestion RBAC (EF-26)."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException

from apps.accounts.models import User, UserRole
from apps.backoffice.models import AuditLog
from apps.knowledge.models import (
    STALE_WARNING_DAYS,
    Career,
    EditorialStatus,
    Program,
    School,
    SchoolSubmission,
    SubmissionStatus,
)
from apps.orientation.models import OrientationSession


class BackofficeRuleError(APIException):
    """Erreur métier du back-office (ex: auto-rétrogradation super_admin)."""

    def __init__(self, detail: str, code: str) -> None:
        self.status_code = status.HTTP_400_BAD_REQUEST
        super().__init__(detail=detail, code=code)


def record_audit_event(
    *,
    actor: User | None,
    action: str,
    target_type: str,
    target_id: str = "",
    metadata: dict | None = None,
) -> AuditLog:
    """Enregistre un événement d'audit immuable (sans aucune PII)."""
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        metadata=metadata or {},
    )


def get_overview_stats() -> dict[str, object]:
    """Calcule les indicateurs globaux de suivi (EF-24, CDC v2 §3)."""
    from apps.chat.models import (
        ChatMessage,
        MessageRole,
        UnansweredQuestion,
        UnansweredStatus,
    )
    from apps.contacts.models import ContactRequest, ContactRequestStatus

    students_qs = User.objects.filter(role=UserRole.STUDENT)
    students_registered = students_qs.count()
    students_email_verified = students_qs.filter(email_verified_at__isnull=False).count()
    students_completed_test = (
        OrientationSession.objects.filter(user__role=UserRole.STUDENT)
        .values("user_id")
        .distinct()
        .count()
    )
    completion_rate = (
        round((students_completed_test / students_registered) * 100, 1)
        if students_registered
        else 0.0
    )

    stale_cutoff = timezone.now() - timedelta(days=STALE_WARNING_DAYS)
    published_programs = Program.objects.filter(status=EditorialStatus.PUBLISHED)
    stale_programs_count = published_programs.filter(verified_at__lt=stale_cutoff).count()

    published_schools = School.objects.filter(status=EditorialStatus.PUBLISHED)

    by_status_rows = (
        ContactRequest.objects.values("status").annotate(total=Count("id")).order_by("status")
    )
    contact_by_status = {row["status"]: row["total"] for row in by_status_rows}
    transmitted_statuses = (
        ContactRequestStatus.TRANSMITTED_BY_ADMIN,
        ContactRequestStatus.IN_REVIEW,
        ContactRequestStatus.ACCEPTED,
        ContactRequestStatus.ENROLLED,
    )
    contact_transmitted = sum(contact_by_status.get(s, 0) for s in transmitted_statuses)

    assistant_msgs = ChatMessage.objects.filter(role=MessageRole.ASSISTANT)
    cost_agg = assistant_msgs.aggregate(total_cost=Sum("estimated_cost_usd"))["total_cost"]

    return {
        "students_registered": students_registered,
        "students_email_verified": students_email_verified,
        "students_completed_orientation_test": students_completed_test,
        "orientation_completion_rate_percent": completion_rate,
        "orientation_sessions_total": OrientationSession.objects.count(),
        "published_programs_count": published_programs.count(),
        "published_careers_count": Career.objects.filter(status=EditorialStatus.PUBLISHED).count(),
        "published_schools_count": published_schools.count(),
        "partner_schools_count": published_schools.filter(is_partner=True).count(),
        "stale_programs_count": stale_programs_count,
        "contact_requests_total": ContactRequest.objects.count(),
        "contact_requests_transmitted": contact_transmitted,
        "contact_requests_by_status": contact_by_status,
        "pending_school_submissions": SchoolSubmission.objects.filter(
            status__in=(SubmissionStatus.RECEIVED, SubmissionStatus.ACKNOWLEDGED)
        ).count(),
        "chat_questions_total": ChatMessage.objects.filter(role=MessageRole.USER).count(),
        "chat_refusals_total": assistant_msgs.filter(is_refusal=True).count(),
        "unanswered_questions_open": UnansweredQuestion.objects.filter(
            status=UnansweredStatus.OPEN
        ).count(),
        "chat_estimated_cost_usd_total": str(cost_agg or Decimal("0.000000")),
    }


@transaction.atomic
def change_user_role(*, actor: User, target_user: User, new_role: str) -> User:
    """Modifie le rôle RBAC d'un compte et journalise l'action (EF-26)."""
    if actor.id == target_user.id and new_role != UserRole.SUPER_ADMIN:
        raise BackofficeRuleError(
            detail="Un Super Administrateur ne peut pas rétrograder son propre compte.",
            code="cannot_demote_self",
        )

    old_role = target_user.role
    target_user.role = new_role
    target_user.is_staff = new_role in {
        UserRole.CONTENT_EDITOR,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    }
    target_user.save(update_fields=["role", "is_staff", "updated_at"])

    record_audit_event(
        actor=actor,
        action="user.role_changed",
        target_type="User",
        target_id=str(target_user.id),
        metadata={"old_role": old_role, "new_role": new_role},
    )
    return target_user
