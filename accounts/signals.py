"""Signal handlers for authentication activity tracking.

Login, logout, and failed-login events are recorded to the central audit log.
Role permission provisioning for the seeded system roles happens on post_migrate.
"""

from django.apps import apps
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_migrate
from django.dispatch import receiver

from core.models import AuditLog

SYSTEM_FULL_ACCESS_ROLES = ("Principal", "Assistant Principal")
SYSTEM_FINANCE_ROLES = ("Accountant",)
PROJECT_APPS = (
    "accounts",
    "academics",
    "analytics",
    "attendance",
    "core",
    "finance",
    "library",
    "promotions",
    "results",
    "settings_app",
    "students",
    "teachers",
    "teacher_workspace",
)
FINANCE_PERMISSIONS = (
    "add_feeitem",
    "change_feeitem",
    "delete_feeitem",
    "view_feeitem",
    "add_feeinvoice",
    "change_feeinvoice",
    "delete_feeinvoice",
    "view_feeinvoice",
    "add_payment",
    "change_payment",
    "delete_payment",
    "view_payment",
    "add_expense",
    "change_expense",
    "delete_expense",
    "view_expense",
)


@receiver(post_migrate)
def provision_system_role_permissions(sender, **kwargs) -> None:
    """Grant project permissions to the seeded system roles.

    post_migrate is emitted once per app, and each app's permissions are only
    created when that app's emission is processed, so provision on the final
    app emission when the permission table is fully populated. Only roles that
    have never had permissions configured are touched, so later administrator
    edits are preserved.
    """
    app_configs = [
        config for config in apps.get_app_configs() if config.models_module is not None
    ]
    if sender is not app_configs[-1]:
        return

    Role = apps.get_model("accounts", "Role")
    Permission = apps.get_model("auth", "Permission")
    content_types = ContentType.objects.filter(app_label__in=PROJECT_APPS)
    all_permissions = list(Permission.objects.filter(content_type__in=content_types))
    if not all_permissions:
        return
    for role in Role.objects.filter(
        name__in=SYSTEM_FULL_ACCESS_ROLES, permissions__isnull=True
    ):
        role.permissions.set(all_permissions)
    finance_permissions = [
        perm for perm in all_permissions if perm.codename in FINANCE_PERMISSIONS
    ]
    settings_view = Permission.objects.filter(
        content_type__app_label="settings_app", codename="view_schoolprofile"
    ).first()
    for role in Role.objects.filter(
        name__in=SYSTEM_FINANCE_ROLES, permissions__isnull=True
    ):
        role.permissions.set(finance_permissions + ([settings_view] if settings_view else []))


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs) -> None:
    """Log a successful login event."""
    AuditLog.record(
        user=user,
        action=AuditLog.Action.LOGIN,
        model_name=user.__class__.__name__,
        object_id=user.pk,
        description=f"{user.get_full_name() or user.username} logged in.",
        ip_address=_client_ip(request),
    )


@receiver(user_logged_out)
def record_logout(sender, request, user, **kwargs) -> None:
    """Log a logout event (user may be None if session expired)."""
    if user is None:
        return
    AuditLog.record(
        user=user,
        action=AuditLog.Action.LOGOUT,
        model_name=user.__class__.__name__,
        object_id=user.pk,
        description=f"{user.get_full_name() or user.username} logged out.",
        ip_address=_client_ip(request),
    )


@receiver(user_login_failed)
def record_failed_login(sender, credentials, request=None, **kwargs) -> None:
    """Log a failed login attempt including the attempted username."""
    username = (credentials or {}).get("username", "unknown")
    AuditLog.record(
        user=None,
        action=AuditLog.Action.LOGIN_FAILED,
        model_name="CustomUser",
        description=f"Failed login attempt for username '{username}'.",
        ip_address=_client_ip(request) if request else None,
    )


def _client_ip(request):
    """Extract the client IP address from a request, if available."""
    if request is None:
        return None
    return getattr(request, "META", {}).get("REMOTE_ADDR")
