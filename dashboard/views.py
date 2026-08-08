"""Views for the dashboard application."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from . import services


class DashboardIndexView(LoginRequiredMixin, TemplateView):
    """Render the main dashboard command center."""

    template_name = "dashboard/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Dashboard"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Dashboard", None)]
        context["stats"] = services.summary_counts()
        context["enrollment_chart"] = services.enrollment_by_year()
        context["gender_chart"] = services.gender_distribution()
        context["class_chart"] = services.class_population()
        context["attendance_chart"] = services.attendance_trend()
        context["admission_chart"] = services.admission_status_distribution()
        context["activity"] = services.recent_activity()
        context["logins"] = services.recent_logins()
        context["quick_actions"] = services.quick_actions(self.request.user)
        return context
