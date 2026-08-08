"""Dashboard aggregation service.

Every statistic is computed from real database queries. Models from
modules that are not yet installed are skipped gracefully so the
dashboard remains functional throughout development.
"""

from datetime import date, timedelta

from django.apps import apps
from django.db.models import Count
from django.utils import timezone


def _model(app_label, model_name):
    """Return a model class or None if the app/model is unavailable."""
    try:
        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


def _count(app_label, model_name):
    """Return the active-object count for a model, or 0."""
    model = _model(app_label, model_name)
    if model is None:
        return 0
    return model.objects.filter(is_active=True).count()


def summary_counts():
    """Return the headline statistics shown on the command center."""
    users = _model("accounts", "CustomUser")
    return {
        "students": _count("students", "Student"),
        "teachers": _count("teachers", "Teacher"),
        "classes": _count("academics", "ClassRoom"),
        "users": users.objects.count() if users else 0,
        "pending_admissions": _count_pending_admissions(),
        "collected_fees": _count_payments(),
        "attendance_today": _count_attendance_today(),
    }


def _count_pending_admissions():
    model = _model("students", "AdmissionApplication")
    if model is None:
        return 0
    return model.objects.filter(status=model.Status.PENDING).count()


def _count_payments():
    model = _model("finance", "Payment")
    if model is None:
        return 0
    return model.objects.filter(is_active=True).count()


def _count_attendance_today():
    model = _model("attendance", "AttendanceRecord")
    if model is None:
        return 0
    return model.objects.filter(date=timezone.localdate()).count()


def enrollment_by_year():
    """Enrollment growth grouped by academic year."""
    model = _model("students", "StudentEnrollment")
    if model is None:
        return []
    rows = (
        model.objects.filter(is_active=True)
        .values_list("academic_year__name")
        .annotate(total=Count("id"))
        .order_by("academic_year__name")
    )
    return [{"label": label or "Unassigned", "value": total} for label, total in rows]


def gender_distribution():
    """Student population split by gender."""
    model = _model("students", "Student")
    if model is None:
        return []
    rows = (
        model.objects.filter(is_active=True)
        .values("gender")
        .annotate(total=Count("id"))
        .order_by("gender")
    )
    return [
        {"label": row["gender"] or "Not specified", "value": row["total"]} for row in rows
    ]


def class_population():
    """Number of students currently enrolled in each class."""
    model = _model("students", "StudentEnrollment")
    if model is None:
        return []
    rows = (
        model.objects.filter(is_active=True, is_current=True)
        .values_list("class_room__name")
        .annotate(total=Count("id"))
        .order_by("class_room__name")
    )
    return [{"label": label or "Unassigned", "value": total} for label, total in rows]


def attendance_trend(days: int = 7):
    """Daily attendance counts for the last ``days`` days."""
    model = _model("attendance", "AttendanceRecord")
    if model is None:
        return []
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    rows = (
        model.objects.filter(date__gte=start, date__lte=today)
        .values("date")
        .annotate(total=Count("id"))
        .order_by("date")
    )
    by_date = {row["date"]: row["total"] for row in rows}
    return [
        {"label": (start + timedelta(days=i)).strftime("%b %d"), "value": by_date.get(start + timedelta(days=i), 0)}
        for i in range(days)
    ]


def admission_status_distribution():
    """Admission applications split by processing status."""
    model = _model("students", "AdmissionApplication")
    if model is None:
        return []
    rows = model.objects.values("status").annotate(total=Count("id"))
    by_status = {row["status"]: row["total"] for row in rows}
    desired = [
        (model.Status.PENDING, "Pending"),
        (model.Status.APPROVED, "Approved"),
        (model.Status.REJECTED, "Rejected"),
        (model.Status.COMPLETED, "Completed"),
    ]
    return [{"label": label, "value": by_status.get(status, 0)} for status, label in desired]


def recent_activity(limit: int = 10):
    """The most recent audit log entries."""
    model = _model("core", "AuditLog")
    if model is None:
        return []
    return list(model.objects.select_related("user")[:limit])


def recent_logins(limit: int = 8):
    """The most recent successful login events."""
    model = _model("core", "AuditLog")
    if model is None:
        return []
    return list(
        model.objects.filter(action=model.Action.LOGIN)
        .select_related("user")[:limit]
    )


def quick_actions(user):
    """Permission-filtered shortcut actions for the current user."""
    actions = [
        {"label": "Add Student", "url": "students:add", "icon": "fa-user-graduate", "perm": "students.add_student"},
        {"label": "Add Teacher", "url": "teachers:add", "icon": "fa-chalkboard-user", "perm": "teachers.add_teacher"},
        {"label": "Record Attendance", "url": "attendance:take", "icon": "fa-calendar-check", "perm": "attendance.add_studentattendance"},
        {"label": "Enter Results", "url": "results:record_session", "icon": "fa-file-pen", "perm": "results.add_studentresult"},
        {"label": "Add User", "url": "accounts:user_add", "icon": "fa-users", "perm": "accounts.add_customuser"},
        {"label": "Record Payment", "url": "finance:invoice_list", "icon": "fa-money-bill-wave", "perm": "finance.add_payment"},
        {"label": "New Admission", "url": "students:admission_add", "icon": "fa-file-signature", "perm": "students.add_admissionapplication"},
    ]
    allowed = []
    for action in actions:
        # Superusers and role-based access are handled by the view layer;
        # here we only hide actions whose app/model does not exist yet.
        if user.has_perm(action["perm"]) or user.is_superuser:
            allowed.append(action)
    return allowed
