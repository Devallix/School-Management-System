"""Root URL configuration for the EBSMS project."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path

def home_redirect(request):
    """Send visitors to the login page, or to the dashboard when signed in."""
    if request.user.is_authenticated:
        return redirect("dashboard:index")
    return redirect("accounts:login")


urlpatterns = [
    path("", home_redirect),
    path("", include("core.urls")),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("academics/", include("academics.urls")),
    path("students/", include("students.urls")),
    path("teachers/", include("teachers.urls")),
    path("teacher/", include("teacher_workspace.urls")),
    path("attendance/", include("attendance.urls")),
    path("results/", include("results.urls")),
    path("promotions/", include("promotions.urls")),
    path("finance/", include("finance.urls")),
    path("library/", include("library.urls")),
    path("analytics/", include("analytics.urls")),
    path("reports/", include("reports.urls")),
    path("settings/", include("settings_app.urls")),
]

if settings.DEBUG:
    import debug_toolbar

    urlpatterns += [path("__debug__/", include(debug_toolbar.urls))]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
