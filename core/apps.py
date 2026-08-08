from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Application config for the shared core module."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Core"
