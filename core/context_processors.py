"""Template context processors for the core application."""

from .models import Notification


def notifications(request):
    """Provide unread count and recent notifications to the navbar."""
    context = {"notification_count": 0, "recent_notifications": []}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        queryset = Notification.objects.filter(recipient=user)
        context["notification_count"] = queryset.filter(is_read=False).count()
        context["recent_notifications"] = queryset[:5]
    return context
