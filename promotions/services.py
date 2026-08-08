"""Business services for the promotions application."""

from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Sum
from django.utils import timezone

from academics.models import AcademicYear, ClassRoom
from core.models import AuditLog
from students.models import StudentEnrollment
from students.services import enroll_student

from .models import PromotionBatch, PromotionRecord

DEFAULT_PROMOTION_THRESHOLD = Decimal("45.00")


def promotion_threshold() -> Decimal:
    """The cumulative score at/above which a student is promoted."""
    from settings_app.models import AcademicConfiguration

    return AcademicConfiguration.get().promotion_threshold or DEFAULT_PROMOTION_THRESHOLD


def student_term_average(student, term) -> Decimal | None:
    """Average total score across all examinations in a single term."""
    from results.models import Examination, StudentResult

    exams = Examination.objects.filter(term=term)
    if not exams.exists():
        return None
    aggregate = (
        StudentResult.objects.filter(student=student, examination__in=exams)
        .aggregate(avg=Avg("total_score"))["avg"]
    )
    return round(aggregate, 2) if aggregate is not None else None


def student_cumulative_average(student, academic_year) -> Decimal | None:
    """Average of the student's term averages across an academic year."""
    from academics.models import Term

    terms = Term.objects.filter(academic_year=academic_year).order_by("start_date")
    term_averages = [
        average
        for term in terms
        if (average := student_term_average(student, term)) is not None
    ]
    if not term_averages:
        return None
    return round(sum(term_averages) / len(term_averages), 2)


def next_class_room(from_class: ClassRoom):
    """Derive the next class from the level chain, or None if graduated."""
    next_level = from_class.level.next_level
    if next_level is None:
        return None
    return ClassRoom.objects.filter(level=next_level, is_active=True).first()


def promotion_candidates(from_class: ClassRoom, from_year: AcademicYear):
    """Return candidate students with their average, grade, and recommended action."""
    from results.services import compute_grade

    enrollments = (
        StudentEnrollment.objects.filter(class_room=from_class, academic_year=from_year, is_current=True, is_active=True)
        .select_related("student")
        .order_by("student__last_name", "student__first_name")
    )
    candidates = []
    threshold = promotion_threshold()
    for enrollment in enrollments:
        average = student_cumulative_average(enrollment.student, from_year)
        if average is None or average >= threshold:
            recommended = "PROMOTED"
        else:
            recommended = "DEMOTED"
        grade, _ = compute_grade(average) if average is not None else ("", "")
        candidates.append(
            {
                "student": enrollment.student,
                "average": average,
                "grade": grade,
                "recommended": recommended,
                "to_class": next_class_room(from_class),
            }
        )
    return candidates


@transaction.atomic
def run_promotion(*, from_class: ClassRoom, from_year: AcademicYear, to_year: AcademicYear, user, name=None) -> PromotionBatch:
    """Execute a promotion batch, creating records and moving enrollments."""
    if to_year == from_year:
        raise ValueError("The destination academic year must differ from the source year.")
    batch = PromotionBatch.objects.create(
        name=name or f"{from_class} Promotion {from_year} -> {to_year}",
        from_academic_year=from_year,
        to_academic_year=to_year,
        status=PromotionBatch.Status.COMPLETED,
        created_by=user,
    )
    promoted = repeated = graduated = 0
    for candidate in promotion_candidates(from_class, from_year):
        student = candidate["student"]
        average = candidate["average"]
        to_class = candidate["to_class"]

        if candidate["recommended"] == "PROMOTED" and to_class is not None:
            status = PromotionRecord.Status.PROMOTED
        elif candidate["recommended"] == "PROMOTED" and to_class is None:
            status = PromotionRecord.Status.GRADUATED
        else:
            status = PromotionRecord.Status.REPEATED
            to_class = from_class

        PromotionRecord.objects.create(
            batch=batch,
            student=student,
            from_class=from_class,
            to_class=to_class,
            status=status,
            average_score=average,
        )

        if status == PromotionRecord.Status.PROMOTED:
            enroll_student(student, to_class, to_year)
            promoted += 1
        elif status == PromotionRecord.Status.GRADUATED:
            StudentEnrollment.objects.filter(student=student, is_current=True).update(is_current=False)
            graduated += 1
        else:
            enroll_student(student, from_class, to_year)
            repeated += 1

    batch.name = name or f"{from_class} Promotion {from_year} -> {to_year} ({timezone.localdate():%d %b %Y})"
    batch.save(update_fields=["name"])

    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE,
        model_name="PromotionBatch",
        object_id=batch.pk,
        description=f"Promotion for {from_class}: {promoted} promoted, {repeated} repeated, {graduated} graduated.",
    )
    return batch
