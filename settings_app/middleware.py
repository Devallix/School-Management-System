"""Maintenance mode middleware for the EBSMS platform."""

from django.contrib.auth.models import AnonymousUser
from django.shortcuts import render

from .services import maintenance_mode_active


class MaintenanceModeMiddleware:
    """Serve a maintenance page to non-staff users while maintenance is enabled."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not maintenance_mode_active():
            return self.get_response(request)

        if request.path.startswith("/admin") or request.path.startswith("/static"):
            return self.get_response(request)

        user = getattr(request, "user", None)
        if isinstance(user, AnonymousUser) or not getattr(user, "is_staff", False):
            from .services import SystemPreference

            return render(
                request,
                "settings_app/maintenance_page.html",
                {"message": SystemPreference.get("maintenance_message", "System under maintenance.")},
                status=503,
            )
        return self.get_response(request)
