"""Business services for the attendance application."""

from datetime import date, datetime, timedelta

from django.db import transaction
from django.utils import timezone

from academics.services import get_current_academic_year, get_current_term
from core.models import AuditLog
from settings_app.models import AcademicConfiguration, SchoolProfile

from .models import AttendanceRecord


@transaction.atomic
def mark_attendance(*, student, class_room, status, date=None, term=None, remarks="", check_in_time=None, user=None) -> AttendanceRecord:
    """Record (or update) a student's attendance for a given date.

    When a ``check_in_time`` is supplied and the school start time is set on
    the school profile, a PRESENT/LATE status is auto-derived: arrivals after
    the start time plus the "Late Arrival Grace" setting are marked LATE.
    Explicit ABSENT/EXCUSED statuses are always respected.
    """
    if date is None:
        date = timezone.localdate()
    academic_year = get_current_academic_year()
    if academic_year is None:
        raise ValueError("No academic year exists yet. Create one first.")
    if term is None:
        term = get_current_term()

    if check_in_time is not None and status in (AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE):
        start_time = SchoolProfile.get().school_start_time
        if start_time is not None:
            grace_minutes = AcademicConfiguration.get().attendance_grace_minutes
            deadline = (datetime.combine(date, start_time) + timedelta(minutes=grace_minutes)).time()
            status = AttendanceRecord.Status.LATE if check_in_time > deadline else AttendanceRecord.Status.PRESENT

    record, _ = AttendanceRecord.objects.update_or_create(
        student=student,
        date=date,
        defaults={
            "class_room": class_room,
            "academic_year": academic_year,
            "term": term,
            "status": status,
            "check_in_time": check_in_time,
            "remarks": remarks,
            "recorded_by": user,
        },
    )
    AuditLog.record(
        user=user,
        action=AuditLog.Action.CREATE,
        model_name="AttendanceRecord",
        object_id=record.pk,
        description=f"Attendance for {student} on {date}: {status}.",
    )
    return record


def attendance_summary(student, term=None, class_room=None) -> dict:
    """Return present/absent/late/excused counts for a student."""
    qs = AttendanceRecord.objects.filter(student=student)
    if term:
        qs = qs.filter(term=term)
    if class_room:
        qs = qs.filter(class_room=class_room)
    totals = {label: qs.filter(status=status).count() for status, label in AttendanceRecord.Status.choices}
    totals["total"] = qs.count()
    totals["present"] = qs.filter(status=AttendanceRecord.Status.PRESENT).count()
    totals["absent"] = qs.filter(status=AttendanceRecord.Status.ABSENT).count()
    totals["late"] = qs.filter(status=AttendanceRecord.Status.LATE).count()
    totals["excused"] = qs.filter(status=AttendanceRecord.Status.EXCUSED).count()
    attended = totals["present"] + totals["late"]
    totals["attendance_rate"] = round((attended / totals["total"] * 100), 1) if totals["total"] else 0.0
    return totals


def class_attendance_on(class_room, date) -> dict:
    """Return the attendance snapshot for a class on a given date."""
    records = AttendanceRecord.objects.filter(class_room=class_room, date=date)
    summary = {"present": 0, "absent": 0, "late": 0, "excused": 0, "total": records.count()}
    for record in records:
        key = record.status.lower()
        summary[key] = summary.get(key, 0) + 1
    return summary
