"""Core application URL configuration."""

from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("search/", views.GlobalSearchView.as_view(), name="search"),
    path("notifications/", views.NotificationListView.as_view(), name="notification_list"),
    path(
        "notifications/mark-all-read/",
        views.NotificationMarkAllReadView.as_view(),
        name="notification_mark_all_read",
    ),
    path(
        "notifications/clear-read/",
        views.NotificationClearReadView.as_view(),
        name="notification_clear_read",
    ),
    path(
        "notifications/<int:pk>/mark-read/",
        views.NotificationMarkReadView.as_view(),
        name="notification_mark_read",
    ),
]
