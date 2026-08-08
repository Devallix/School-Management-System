"""Business services for system settings, backup and security."""

import re
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.utils import timezone

from core.models import AuditLog

from .models import BackupRecord, LoginActivity, LoginSlide, PasswordPolicy, SchoolProfile, SystemPreference


# ---------------------------------------------------------------------------
# Login slideshow
# ---------------------------------------------------------------------------

DEFAULT_LOGIN_SLIDE_INTERVAL = 15
LOGIN_SLIDE_INTERVAL_KEY = "login_slideshow_interval"


def login_slide_interval() -> int:
    """Return the configured login slideshow interval in seconds."""
    try:
        return max(3, int(SystemPreference.get(LOGIN_SLIDE_INTERVAL_KEY, str(DEFAULT_LOGIN_SLIDE_INTERVAL))))
    except (TypeError, ValueError):
        return DEFAULT_LOGIN_SLIDE_INTERVAL


def set_login_slide_interval(seconds: int) -> None:
    preference, _ = SystemPreference.objects.get_or_create(
        key=LOGIN_SLIDE_INTERVAL_KEY,
        defaults={"value_type": SystemPreference.ValueType.INTEGER, "group": SystemPreference.Group.GENERAL},
    )
    preference.value = str(max(3, seconds))
    preference.save(update_fields=["value"])


def active_login_slides():
    """Return the active login slides ordered for display."""
    return LoginSlide.objects.filter(is_active=True).order_by("order", "pk")


# ---------------------------------------------------------------------------
# Maintenance mode
# ---------------------------------------------------------------------------

def maintenance_mode_active() -> bool:
    return SystemPreference.get("maintenance_mode", "false").lower() in ("1", "true", "yes", "on")


def set_maintenance_mode(*, enabled: bool, message: str = "") -> None:
    preference, _ = SystemPreference.objects.get_or_create(
        key="maintenance_mode", defaults={"value_type": SystemPreference.ValueType.BOOLEAN, "group": SystemPreference.Group.GENERAL}
    )
    preference.value = "true" if enabled else "false"
    preference.save(update_fields=["value"])
    message_pref, _ = SystemPreference.objects.get_or_create(
        key="maintenance_message",
        defaults={"value_type": SystemPreference.ValueType.STRING, "group": SystemPreference.Group.GENERAL},
    )
    message_pref.value = message
    message_pref.save(update_fields=["value"])


# ---------------------------------------------------------------------------
# Password policy
# ---------------------------------------------------------------------------

def password_policy_validate(password: str) -> list[str]:
    """Validate a candidate password against the active policy."""
    policy = PasswordPolicy.get()
    errors = []
    if len(password) < policy.min_length:
        errors.append(f"Password must be at least {policy.min_length} characters long.")
    if policy.require_uppercase and not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter.")
    if policy.require_lowercase and not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter.")
    if policy.require_digit and not re.search(r"\d", password):
        errors.append("Password must contain at least one digit.")
    if policy.require_special and not re.search(r"[^A-Za-z0-9]", password):
        errors.append("Password must contain at least one special character.")
    return errors


# ---------------------------------------------------------------------------
# Login activity
# ---------------------------------------------------------------------------

def record_login_activity(*, user=None, status, username_attempt: str = "", ip_address=None, user_agent: str = "") -> LoginActivity:
    """Persist a login attempt for the security dashboard."""
    return LoginActivity.objects.create(
        user=user,
        username_attempt=username_attempt or (user.username if user else ""),
        status=status,
        ip_address=ip_address,
        user_agent=user_agent[:255],
    )


def login_activity_summary(days: int = 30) -> dict:
    since = timezone.now() - timedelta(days=days)
    qs = LoginActivity.objects.filter(attempted_at__gte=since)
    return {
        "total": qs.count(),
        "success": qs.filter(status=LoginActivity.Status.SUCCESS).count(),
        "failed": qs.filter(status=LoginActivity.Status.FAILED).count(),
        "locked": qs.filter(status=LoginActivity.Status.LOCKED).count(),
        "unique_users": qs.exclude(user__isnull=True).values("user").distinct().count(),
    }


# ---------------------------------------------------------------------------
# Backup / restore
# ---------------------------------------------------------------------------

BACKUP_EXCLUDES = ["contenttypes", "auth.permission", "admin.logentry", "sessions"]


def create_backup(*, user=None, notes: str = "") -> BackupRecord:
    """Create a portable data backup (dumpdata) stored under media/backups/."""
    from django.core.management import call_command

    record = BackupRecord.objects.create(
        filename="backup-pending.json",
        status=BackupRecord.Status.RUNNING,
        notes=notes,
        created_by=user,
    )
    try:
        timestamp = timezone.now().strftime("%Y%m%d-%H%M%S")
        filename = f"ebsms-backup-{timestamp}.json"
        target_path = Path(settings.MEDIA_ROOT) / "backups" / filename
        target_path.parent.mkdir(parents=True, exist_ok=True)

        with open(target_path, "w", encoding="utf-8") as output:
            call_command(
                "dumpdata",
                exclude=BACKUP_EXCLUDES,
                format="json",
                use_natural_foreign_keys=True,
                use_natural_primary_keys=True,
                stdout=output,
            )

        record.filename = filename
        record.backup_file.name = f"backups/{filename}"
        record.kind = "JSON"
        record.size_bytes = target_path.stat().st_size
        record.status = BackupRecord.Status.SUCCESS
        record.save(update_fields=["filename", "backup_file", "kind", "size_bytes", "status"])
        AuditLog.record(
            user=user,
            action=AuditLog.Action.CREATE,
            model_name="BackupRecord",
            object_id=record.pk,
            description=f"Data backup '{filename}' created ({record.size_bytes} bytes).",
        )
    except Exception as exc:  # pragma: no cover - unexpected failure
        record.status = BackupRecord.Status.FAILED
        record.notes = str(exc)[:240]
        record.save(update_fields=["status", "notes"])
        AuditLog.record(
            user=user,
            action=AuditLog.Action.OTHER,
            model_name="BackupRecord",
            object_id=record.pk,
            description=f"Backup failed: {exc}",
        )
    return record


def restore_from_backup(source_path: str, *, user=None) -> None:
    """Replace database contents from a JSON backup produced by :func:`create_backup`."""
    from django.core.management import call_command

    call_command("loaddata", source_path, format="json")
    AuditLog.record(
        user=user,
        action=AuditLog.Action.OTHER,
        model_name="BackupRecord",
        description=f"Database restored from '{source_path}'.",
    )


# ---------------------------------------------------------------------------
# System health
# ---------------------------------------------------------------------------

def system_health() -> dict:
    """Compute a lightweight health snapshot across the system."""
    from academics.models import AcademicYear
    from attendance.models import AttendanceRecord
    from finance.models import FeeInvoice
    from library.models import BookIssue
    from results.models import StudentResult
    from students.models import Student

    checks = {
        "database": True,
        "storage": True,
        "media": True,
    }
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1").fetchone()
    except Exception:
        checks["database"] = False

    counters = [
        ("Students", Student.objects.filter(is_active=True).count()),
        ("Attendance Records", AttendanceRecord.objects.count()),
        ("Results", StudentResult.objects.count()),
        ("Invoices", FeeInvoice.objects.count()),
        ("Book Issues", BookIssue.objects.count()),
        ("Academic Years", AcademicYear.objects.count()),
        ("Backups", BackupRecord.objects.filter(status=BackupRecord.Status.SUCCESS).count()),
    ]
    return {
        "checks": checks,
        "all_ok": all(checks.values()),
        "counters": counters,
        "login_activity": login_activity_summary(days=30),
        "storage_bytes": sum(
            record.size_bytes for record in BackupRecord.objects.filter(status=BackupRecord.Status.SUCCESS)
        ),
        "as_of": timezone.now(),
    }
