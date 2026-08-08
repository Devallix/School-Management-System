"""Core application views."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import ListView, TemplateView

from academics.models import ClassRoom, Subject
from students.models import Guardian, Student
from teachers.models import Teacher

from .models import Notification


class NotificationListView(LoginRequiredMixin, ListView):
    """Paginated list of the current user's notifications."""

    model = Notification
    template_name = "core/notification_list.html"
    context_object_name = "notifications"
    paginate_by = 15

    def get_queryset(self):
        queryset = Notification.objects.filter(recipient=self.request.user)
        status = self.request.GET.get("status", "")
        if status == "read":
            queryset = queryset.filter(is_read=True)
        elif status == "unread":
            queryset = queryset.filter(is_read=False)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Notifications"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Notifications", None)]
        context["active_status"] = self.request.GET.get("status", "")
        return context


class NotificationMarkReadView(LoginRequiredMixin, View):
    """Mark a single notification as read."""

    def post(self, request, *args, **kwargs):
        notification = get_object_or_404(
            Notification, pk=kwargs["pk"], recipient=request.user
        )
        notification.mark_read()
        return redirect(request.POST.get("next") or "core:notification_list")


class NotificationMarkAllReadView(LoginRequiredMixin, View):
    """Mark every notification of the current user as read."""

    def post(self, request):
        Notification.objects.filter(recipient=request.user, is_read=False).update(
            is_read=True
        )
        return redirect(request.POST.get("next") or "core:notification_list")


class NotificationClearReadView(LoginRequiredMixin, View):
    """Delete every read notification of the current user."""

    def post(self, request):
        count, _ = Notification.objects.filter(
            recipient=request.user, is_read=True
        ).delete()
        return redirect(request.POST.get("next") or "core:notification_list")


class GlobalSearchView(LoginRequiredMixin, TemplateView):
    """Cross-module quick search used by the topbar search box."""

    template_name = "core/search.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        q = self.request.GET.get("q", "").strip()
        context["q"] = q
        context["page_title"] = "Search Results"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Search", None)]

        if q:
            context["students"] = Student.objects.filter(
                Q(admission_number__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(other_names__icontains=q)
            )[:10]
            context["teachers"] = Teacher.objects.filter(
                Q(employee_number__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(other_names__icontains=q)
            )[:10]
            context["guardians"] = Guardian.objects.filter(
                Q(first_name__icontains=q) | Q(last_name__icontains=q)
            )[:5]
            context["classes"] = ClassRoom.objects.filter(name__icontains=q)[:10]
            context["subjects"] = Subject.objects.filter(name__icontains=q)[:10]
        return context
