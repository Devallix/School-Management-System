from django.apps import AppConfig


class SettingsAppConfig(AppConfig):
    name = "settings_app"
    verbose_name = "System Settings"

    def ready(self) -> None:
        from . import signals  # noqa: F401
