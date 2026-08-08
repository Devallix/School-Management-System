"""Middleware for the accounts application."""

from django.contrib.auth import logout
from django.shortcuts import redirect


class AccountStatusMiddleware:
    """Force deactivated users out of the system.

    If an authenticated user has been deactivated (``is_active = False``)
    while their session is still live, log them out and send them to the
    login page so account status enforcement takes effect immediately.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not request.user.is_active:
            logout(request)
            return redirect("accounts:login")
        return self.get_response(request)
