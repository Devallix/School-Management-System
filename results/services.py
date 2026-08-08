"""Business services for the results application."""

from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Q, Sum

from core.models import AuditLog

from settings_app.models import GradeBand, GradeScheme

from .models import Examination, StudentResult

MAX_CLASS_SCORE = Decimal("40.00")
MAX_EXAM_SCORE = Decimal("60.00")
MAX_TOTAL_SCORE = MAX_CLASS_SCORE + MAX_EXAM_SCORE


def compute_grade(total: Decimal) -> tuple[str, str]:
    """Return (grade, remark) for a given total using the active grade scheme's score ranges."""
    active_scheme = GradeScheme.get_active()
    if active_scheme:
        band = (
            active_scheme.bands.filter(min_score__lte=total)
            .filter(Q(max_score__gte=total) | Q(max_score__isnull=True))
            .order_by("-min_score")
            .first()
        )
        if band:
            return band.grade, band.remark
    return "F9", "Fail"


def _validated_scores(class_score, exam_score) -> tuple[Decimal, Decimal]:
    class_score = Decimal(class_score or 0)
    exam_score = Decimal(exam_score or 0)
    if not (0 <= class_score <= MAX_CLASS_SCORE):
        raise ValueError(f"Class score must be between 0 and {MAX_CLASS_SCORE}.")
    if not (0 <= exam_score <= MAX_EXAM_SCORE):
        raise ValueError(f"Exam score must be between 0 and {MAX_EXAM_SCORE}.")
    return class_score, exam_score


@transaction.atomic
def save_result(*, student, examination: Examination, subject, class_room, class_score, exam_score, user=None) -> StudentResult:
    """Save (create or update) a result, computing total, grade, and remark."""
    class_score, exam_score = _validated_scores(class_score, exam_score)
    total = class_score + exam_score
    grade, remark = compute_grade(total)
    result, created = StudentResult.objects.update_or_create(
        student=student,
        examination=examination,
        subject=subject,
        defaults={
            "class_room": class_room,
            "class_score": class_score,
            "exam_score": exam_score,
            "total_score": total,
            "grade": grade,
            "remark": remark,
            "recorded_by": user,
        },
    )
    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE if created else AuditLog.Action.UPDATE,
        model_name="StudentResult",
        object_id=result.pk,
        description=f"Result {student} - {subject}: {total} ({grade}).",
    )
    return result


def student_term_results(student, term):
    """Aggregate results per subject for a student across a term's examinations."""
    exams = Examination.objects.filter(term=term)
    if not exams.exists():
        return [], 0.0
    subjects = (
        StudentResult.objects.filter(student=student, examination__in=exams)
        .values("subject_id", "subject__name")
        .annotate(avg_score=Avg("total_score"))
        .order_by("subject__name")
    )
    rows = [{"name": row["subject__name"], "avg_score": round(row["avg_score"], 2)} for row in subjects]
    total_avg = round(sum(row["avg_score"] for row in rows) / len(rows), 2) if rows else 0.0
    return rows, total_avg


def class_term_performance(class_room, term):
    """Return per-subject class averages and the number of results for a term."""
    exams = Examination.objects.filter(term=term)
    if not exams.exists():
        return []
    rows = (
        StudentResult.objects.filter(class_room=class_room, examination__in=exams)
        .values("subject__name")
        .annotate(avg=Avg("total_score"), count=Sum(1))
        .order_by("subject__name")
    )
    return [{"subject": row["subject__name"], "avg": round(row["avg"], 2), "count": row["count"]} for row in rows]


def class_rankings(class_room, examination):
    """Rank students in a class for an examination by total score."""
    aggregates = (
        StudentResult.objects.filter(class_room=class_room, examination=examination)
        .values("student_id", "student__first_name", "student__last_name", "student__admission_number")
        .annotate(total=Sum("total_score"))
        .order_by("-total")
    )
    ranked = []
    for index, row in enumerate(aggregates, start=1):
        ranked.append(
            {
                "position": index,
                "student_id": row["student_id"],
                "name": f"{row['student__first_name']} {row['student__last_name']}".strip(),
                "admission_number": row["student__admission_number"],
                "total": round(row["total"], 2),
            }
        )
    return ranked
