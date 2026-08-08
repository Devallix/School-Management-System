from django.apps import AppConfig


class DashboardConfig(AppConfig):
    """Application config for the dashboard command center."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "dashboard"
    verbose_name = "Dashboard"
