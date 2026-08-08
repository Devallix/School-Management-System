"""Signal handlers for login activity tracking."""

from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver

from core.models import AuditLog

from .models import LoginActivity
from .services import record_login_activity


@receiver(user_logged_in)
def record_successful_login(sender, request, user, **kwargs) -> None:
    """Record a successful login to LoginActivity."""
    ip = getattr(request, "META", {}).get("REMOTE_ADDR")
    user_agent = getattr(request, "META", {}).get("HTTP_USER_AGENT", "")
    record_login_activity(user=user, status=LoginActivity.Status.SUCCESS, ip_address=ip, user_agent=user_agent)


@receiver(user_login_failed)
def record_failed_login(sender, credentials, request=None, **kwargs) -> None:
    """Record a failed login attempt to LoginActivity."""
    username = (credentials or {}).get("username", "unknown")
    ip = getattr(request, "META", {}).get("REMOTE_ADDR") if request else None
    user_agent = getattr(request, "META", {}).get("HTTP_USER_AGENT", "") if request else ""
    record_login_activity(
        user=None,
        status=LoginActivity.Status.FAILED,
        username_attempt=username,
        ip_address=ip,
        user_agent=user_agent,
    )
    AuditLog.record(
        user=None,
        action=AuditLog.Action.LOGIN_FAILED,
        model_name="CustomUser",
        description=f"Failed login attempt for username '{username}'.",
        ip_address=ip,
    )
