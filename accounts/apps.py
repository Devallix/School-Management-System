from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Application config for the authentication and user management module."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Accounts & Users"

    def ready(self) -> None:
        """Import signal handlers when the app registry is ready."""
        from . import signals  # noqa: F401
