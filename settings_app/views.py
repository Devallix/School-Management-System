"""Views for the settings application."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, TemplateView
from django.views.generic.edit import CreateView, UpdateView

from accounts.permissions import permission_required
from academics.models import AcademicYear
from core.mixins import (
    EBSPermissionMixin,
    EBSMSCreateView,
    EBSMSListView,
    EBSMSUpdateView,
    ToggleActiveView,
)
from core.models import AuditLog
from core.services import export_csv_response
from finance.forms import FeeItemForm
from finance.models import FeeItem

from .forms import (
    AcademicConfigurationForm,
    AdmissionNumberConfigForm,
    EmployeeNumberConfigForm,
    GradeBandForm,
    GradeSchemeForm,
    LoginSlideForm,
    LoginSlideIntervalForm,
    MaintenanceModeForm,
    PasswordPolicyForm,
    SchoolProfileForm,
    SystemPreferenceForm,
    UserPreferenceForm,
)
from .models import (
    AcademicConfiguration,
    AdmissionNumberConfig,
    BackupRecord,
    EmployeeNumberConfig,
    GradeBand,
    GradeScheme,
    LoginActivity,
    LoginSlide,
    PasswordPolicy,
    SchoolProfile,
    SystemPreference,
    UserPreference,
)
from .services import (
    active_login_slides,
    create_backup,
    login_activity_summary,
    login_slide_interval,
    maintenance_mode_active,
    restore_from_backup,
    set_login_slide_interval,
    set_maintenance_mode,
    system_health,
)


class SettingsIndexView(LoginRequiredMixin, EBSPermissionMixin, TemplateView):
    template_name = "settings_app/index.html"
    permission_required = "settings_app.view_schoolprofile"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["profile"] = SchoolProfile.get()
        context["maintenance_on"] = maintenance_mode_active()
        context["login_summary"] = login_activity_summary(days=30)
        context["backup_count"] = BackupRecord.objects.filter(status=BackupRecord.Status.SUCCESS).count()
        context["audit_count"] = AuditLog.objects.count()
        context["page_title"] = "Settings"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", None)]
        return context


class SchoolProfileView(LoginRequiredMixin, UpdateView):
    template_name = "core/form.html"
    form_class = SchoolProfileForm
    success_url = reverse_lazy("settings_app:profile")

    def get_object(self, queryset=None):
        return SchoolProfile.get()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "School Profile"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("School Profile", None)]
        context["cancel_url_name"] = "settings_app:index"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "School profile updated.")
        return response


class AcademicConfigView(LoginRequiredMixin, UpdateView):
    template_name = "core/form.html"
    form_class = AcademicConfigurationForm
    success_url = reverse_lazy("settings_app:academic")

    def get_object(self, queryset=None):
        return AcademicConfiguration.get()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Academic Configuration"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Academic", None)]
        context["cancel_url_name"] = "settings_app:index"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Academic configuration updated.")
        return response


class AdmissionNumberConfigView(LoginRequiredMixin, UpdateView):
    template_name = "core/form.html"
    form_class = AdmissionNumberConfigForm
    success_url = reverse_lazy("settings_app:admission_numbering")

    def get_object(self, queryset=None):
        return AdmissionNumberConfig.get()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Admission Numbering"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Admission Numbering", None)]
        context["cancel_url_name"] = "settings_app:index"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Admission number settings updated.")
        return response


class EmployeeNumberConfigView(LoginRequiredMixin, UpdateView):
    template_name = "core/form.html"
    form_class = EmployeeNumberConfigForm
    success_url = reverse_lazy("settings_app:employee_numbering")

    def get_object(self, queryset=None):
        return EmployeeNumberConfig.get()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Employee Numbering"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Employee Numbering", None)]
        context["cancel_url_name"] = "settings_app:index"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Employee number settings updated.")
        return response


class PreferenceListView(LoginRequiredMixin, ListView):
    template_name = "settings_app/preference_list.html"
    model = SystemPreference
    context_object_name = "preferences"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "System Preferences"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Preferences", None)]
        return context


class PreferenceCreateView(LoginRequiredMixin, CreateView):
    template_name = "core/form.html"
    form_class = SystemPreferenceForm
    success_url = reverse_lazy("settings_app:preferences")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Add Preference"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Preferences", "settings_app:preferences"), ("Add", None)]
        context["cancel_url_name"] = "settings_app:preferences"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Preference '{self.object.key}' created.")
        return response


class PreferenceUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "core/form.html"
    form_class = SystemPreferenceForm
    success_url = reverse_lazy("settings_app:preferences")
    model = SystemPreference

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Edit Preference - {self.object.key}"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Preferences", "settings_app:preferences"), ("Edit", None)]
        context["cancel_url_name"] = "settings_app:preferences"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Preference '{self.object.key}' updated.")
        return response


@permission_required("settings_app.change_systempreference")
def preference_toggle(request, pk):
    """Toggle a boolean preference between true and false."""
    preference = get_object_or_404(SystemPreference, pk=pk)
    if preference.value_type != SystemPreference.ValueType.BOOLEAN:
        messages.warning(request, "Only boolean preferences can be toggled.")
    else:
        preference.value = "false" if preference.typed_value() else "true"
        preference.save(update_fields=["value"])
        messages.success(request, f"Preference '{preference.key}' set to '{preference.value}'.")
    return redirect("settings_app:preferences")


class UserPreferenceView(LoginRequiredMixin, UpdateView):
    template_name = "core/form.html"
    form_class = UserPreferenceForm
    success_url = reverse_lazy("settings_app:user_preferences")

    def get_object(self, queryset=None):
        return UserPreference.get(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "My Preferences"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("My Preferences", None)]
        context["cancel_url_name"] = "settings_app:index"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Your preferences were saved.")
        return response


class PasswordPolicyView(LoginRequiredMixin, UpdateView):
    template_name = "core/form.html"
    form_class = PasswordPolicyForm
    success_url = reverse_lazy("settings_app:password_policy")

    def get_object(self, queryset=None):
        return PasswordPolicy.get()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Password Policy"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Password Policy", None)]
        context["cancel_url_name"] = "settings_app:index"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Password policy updated.")
        return response


class LoginActivityListView(LoginRequiredMixin, ListView):
    template_name = "settings_app/login_activity.html"
    model = LoginActivity
    context_object_name = "activities"
    paginate_by = 25

    def get_queryset(self):
        qs = LoginActivity.objects.select_related("user").all()
        status = self.request.GET.get("status", "").upper()
        if status:
            qs = qs.filter(status=status)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(username_attempt__icontains=q)
                | Q(user__username__icontains=q)
                | Q(ip_address__icontains=q)
            )
        return qs.order_by("-attempted_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["summary"] = login_activity_summary(days=30)
        context["status_filter"] = self.request.GET.get("status", "").upper()
        context["query"] = self.request.GET.get("q", "").strip()
        context["page_title"] = "Login Activity"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Login Activity", None)]
        return context


@permission_required("settings_app.view_loginactivity")
def login_activity_export(request):
    qs = LoginActivity.objects.select_related("user").all()[:2000]
    headers = ["User", "Username Attempt", "Status", "IP Address", "User Agent", "Attempted At"]
    rows = [
        [
            str(item.user) if item.user else "",
            item.username_attempt,
            item.get_status_display(),
            item.ip_address or "",
            item.user_agent,
            item.attempted_at,
        ]
        for item in qs
    ]
    return export_csv_response("login_activity.csv", headers, rows)


class AuditLogListView(LoginRequiredMixin, ListView):
    template_name = "settings_app/audit_logs.html"
    model = AuditLog
    context_object_name = "logs"
    paginate_by = 25

    def get_queryset(self):
        qs = AuditLog.objects.select_related("user").all()
        action = self.request.GET.get("action", "").upper()
        if action:
            qs = qs.filter(action=action)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(description__icontains=q) | Q(model_name__icontains=q) | Q(user__username__icontains=q))
        return qs.order_by("-timestamp")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["action_filter"] = self.request.GET.get("action", "").upper()
        context["query"] = self.request.GET.get("q", "").strip()
        context["actions"] = AuditLog.Action.choices
        context["page_title"] = "Audit Logs"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Audit Logs", None)]
        return context


@permission_required("core.view_auditlog")
def audit_log_export(request):
    qs = AuditLog.objects.select_related("user").all()[:2000]
    headers = ["User", "Action", "Model", "Object ID", "Description", "IP Address", "Timestamp"]
    rows = [
        [
            item.user.get_full_name() or item.user.username if item.user else "",
            item.get_action_display(),
            item.model_name,
            item.object_id or "",
            item.description,
            item.ip_address or "",
            item.timestamp,
        ]
        for item in qs
    ]
    return export_csv_response("audit_logs.csv", headers, rows)


class BackupListView(LoginRequiredMixin, ListView):
    template_name = "settings_app/backups.html"
    model = BackupRecord
    context_object_name = "backups"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Backup & Restore"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Backup & Restore", None)]
        return context


@permission_required("settings_app.add_backuprecord")
def backup_create(request):
    record = create_backup(user=request.user, notes=request.POST.get("notes", ""))
    if record.status == BackupRecord.Status.SUCCESS:
        messages.success(request, f"Backup '{record.filename}' created successfully.")
    else:
        messages.error(request, "Backup failed. See the backup record for details.")
    return redirect("settings_app:backups")


@permission_required("settings_app.view_backuprecord")
def backup_download(request, pk):
    record = get_object_or_404(BackupRecord, pk=pk)
    if not record.backup_file:
        messages.error(request, "This backup has no stored file.")
        return redirect("settings_app:backups")
    response = redirect(record.backup_file.url)
    return response


@permission_required("settings_app.change_backuprecord")
def backup_restore(request, pk):
    record = get_object_or_404(BackupRecord, pk=pk)
    if not record.backup_file:
        messages.error(request, "This backup has no stored file.")
        return redirect("settings_app:backups")
    try:
        restore_from_backup(record.backup_file.path, user=request.user)
        messages.success(request, "Database restored from backup successfully.")
    except Exception as exc:
        messages.error(request, f"Restore failed: {exc}")
    return redirect("settings_app:backups")


class MaintenanceView(LoginRequiredMixin, TemplateView):
    template_name = "settings_app/maintenance.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["maintenance_on"] = maintenance_mode_active()
        context["form"] = MaintenanceModeForm(
            initial={
                "enabled": context["maintenance_on"],
                "message": SystemPreference.get("maintenance_message", ""),
            }
        )
        context["page_title"] = "Maintenance Mode"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Maintenance", None)]
        return context

    def post(self, request, *args, **kwargs):
        form = MaintenanceModeForm(request.POST)
        if form.is_valid():
            set_maintenance_mode(enabled=form.cleaned_data["enabled"], message=form.cleaned_data["message"])
            state = "enabled" if form.cleaned_data["enabled"] else "disabled"
            messages.success(request, f"Maintenance mode {state}.")
        else:
            messages.error(request, "Invalid maintenance form data.")
        return redirect("settings_app:maintenance")


class HealthView(LoginRequiredMixin, TemplateView):
    template_name = "settings_app/health.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["health"] = system_health()
        context["page_title"] = "System Health"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("System Health", None)]
        return context


class LoginSlideListView(LoginRequiredMixin, EBSPermissionMixin, ListView):
    template_name = "settings_app/login_slides.html"
    model = LoginSlide
    context_object_name = "slides"
    paginate_by = 20
    permission_required = "settings_app.view_loginslide"

    def get_queryset(self):
        return active_login_slides()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["interval_form"] = LoginSlideIntervalForm(
            initial={"interval_seconds": login_slide_interval()}
        )
        context["page_title"] = "Login Slideshow"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Login Slideshow", None)]
        return context


class LoginSlideCreateView(LoginRequiredMixin, EBSPermissionMixin, CreateView):
    template_name = "core/form.html"
    form_class = LoginSlideForm
    model = LoginSlide
    success_url = reverse_lazy("settings_app:login_slides")
    permission_required = "settings_app.add_loginslide"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Add Login Slide"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Login Slideshow", "settings_app:login_slides"), ("Add", None)]
        context["cancel_url_name"] = "settings_app:login_slides"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Slide '{self.object}' added to the slideshow.")
        return response


class LoginSlideUpdateView(LoginRequiredMixin, EBSPermissionMixin, UpdateView):
    template_name = "core/form.html"
    form_class = LoginSlideForm
    model = LoginSlide
    success_url = reverse_lazy("settings_app:login_slides")
    permission_required = "settings_app.change_loginslide"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Edit Slide - {self.object}"
        context["page_breadcrumbs"] = [("Home", "dashboard:index"), ("Settings", "settings_app:index"), ("Login Slideshow", "settings_app:login_slides"), ("Edit", None)]
        context["cancel_url_name"] = "settings_app:login_slides"
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Slide '{self.object}' updated.")
        return response


@permission_required("settings_app.change_loginslide")
def login_slide_toggle(request, pk):
    slide = get_object_or_404(LoginSlide, pk=pk)
    if slide.is_active:
        slide.archive()
        messages.success(request, f"Slide '{slide}' hidden from the slideshow.")
    else:
        slide.restore()
        messages.success(request, f"Slide '{slide}' is now shown on the login page.")
    return redirect("settings_app:login_slides")


@permission_required("settings_app.delete_loginslide")
def login_slide_delete(request, pk):
    slide = get_object_or_404(LoginSlide, pk=pk)
    slide.delete()
    messages.success(request, f"Slide '{slide}' deleted.")
    return redirect("settings_app:login_slides")


@permission_required("settings_app.change_loginslide")
def login_slide_interval_update(request):
    form = LoginSlideIntervalForm(request.POST or None)
    if form.is_valid():
        set_login_slide_interval(form.cleaned_data["interval_seconds"])
        messages.success(request, f"Slideshow duration set to {form.cleaned_data['interval_seconds']} seconds.")
    else:
        messages.error(request, "Invalid slideshow duration.")
    return redirect("settings_app:login_slides")


class GradeSchemeListView(LoginRequiredMixin, ListView):
    template_name = "settings_app/grade_scheme_list.html"
    model = GradeScheme
    context_object_name = "schemes"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_scheme"] = GradeScheme.get_active()
        context["page_title"] = "Grading Setup"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Settings", "settings_app:index"),
            ("Grading Setup", None),
        ]
        return context


class GradeSchemeCreateView(LoginRequiredMixin, CreateView):
    model = GradeScheme
    form_class = GradeSchemeForm
    template_name = "core/form.html"
    success_url = reverse_lazy("settings_app:grading")
    module_name = "Grade Scheme"
    module_url_name = "settings_app:grading"

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditLog.record(
            user=self.request.user,
            action=AuditLog.Action.CREATE,
            model_name="GradeScheme",
            object_id=self.object.pk,
            description=f"Created grade scheme '{self.object.name}'.",
        )
        messages.success(self.request, f"Grade scheme '{self.object.name}' created.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Create Grade Scheme"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Settings", "settings_app:index"),
            ("Grading Setup", "settings_app:grading"),
            ("Create Scheme", None),
        ]
        return context


class GradeSchemeUpdateView(LoginRequiredMixin, UpdateView):
    model = GradeScheme
    form_class = GradeSchemeForm
    template_name = "core/form.html"
    success_url = reverse_lazy("settings_app:grading")
    module_name = "Grade Scheme"
    module_url_name = "settings_app:grading"

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditLog.record(
            user=self.request.user,
            action=AuditLog.Action.UPDATE,
            model_name="GradeScheme",
            object_id=self.object.pk,
            description=f"Updated grade scheme '{self.object.name}'.",
        )
        messages.success(self.request, f"Grade scheme '{self.object.name}' updated.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Edit Scheme — {self.object.name}"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Settings", "settings_app:index"),
            ("Grading Setup", "settings_app:grading"),
            ("Edit Scheme", None),
        ]
        return context


@permission_required("settings_app.change_gradescheme")
def grade_scheme_activate(request, pk):
    scheme = get_object_or_404(GradeScheme, pk=pk)
    GradeScheme.objects.filter(is_active=True).update(is_active=False)
    scheme.is_active = True
    scheme.save(update_fields=["is_active"])
    AuditLog.record(
        user=request.user,
        action=AuditLog.Action.UPDATE,
        model_name="GradeScheme",
        object_id=scheme.pk,
        description=f"Activated grade scheme '{scheme.name}'.",
    )
    messages.success(request, f"Grade scheme '{scheme.name}' is now active.")
    return redirect("settings_app:grading")


class GradeBandCreateView(LoginRequiredMixin, CreateView):
    model = GradeBand
    form_class = GradeBandForm
    template_name = "core/form.html"
    success_url = reverse_lazy("settings_app:grading")
    module_name = "Grade Band"
    module_url_name = "settings_app:grading"

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditLog.record(
            user=self.request.user,
            action=AuditLog.Action.CREATE,
            model_name="GradeBand",
            object_id=self.object.pk,
            description=f"Added grade band {self.object.grade} ({self.object.min_score}-{self.object.max_score}) to '{self.object.scheme}'.",
        )
        messages.success(self.request, f"Grade band {self.object.grade} added.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "Add Grade Band"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Settings", "settings_app:index"),
            ("Grading Setup", "settings_app:grading"),
            ("Add Band", None),
        ]
        return context


class GradeBandUpdateView(LoginRequiredMixin, UpdateView):
    model = GradeBand
    form_class = GradeBandForm
    template_name = "core/form.html"
    success_url = reverse_lazy("settings_app:grading")
    module_name = "Grade Band"
    module_url_name = "settings_app:grading"

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditLog.record(
            user=self.request.user,
            action=AuditLog.Action.UPDATE,
            model_name="GradeBand",
            object_id=self.object.pk,
            description=f"Updated grade band {self.object.grade} ({self.object.min_score}-{self.object.max_score}).",
        )
        messages.success(self.request, f"Grade band {self.object.grade} updated.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = f"Edit Band — {self.object.grade}"
        context["page_breadcrumbs"] = [
            ("Home", "dashboard:index"),
            ("Settings", "settings_app:index"),
            ("Grading Setup", "settings_app:grading"),
            ("Edit Band", None),
        ]
        return context


@permission_required("settings_app.delete_gradeband")
def grade_band_delete(request, pk):
    band = get_object_or_404(GradeBand, pk=pk)
    band.delete()
    messages.success(request, f"Grade band {band.grade} deleted.")
    return redirect("settings_app:grading")


class FeeItemListView(EBSMSListView):
    """Settings page listing of fee items, filterable by academic year."""

    model = FeeItem
    template_name = "core/list.html"
    search_fields = ("name", "description")
    module_name = "Fee Items"
    add_url_name = "settings_app:fee_item_add"
    extra_breadcrumbs = (("Settings", "settings_app:index"), ("Fee Items", None),)
    columns = (
        ("Fee", "name"),
        ("Description", "description"),
        ("Amount (GHS)", "amount"),
        ("Year", "academic_year"),
        ("Required", "is_required"),
        ("Status", "is_active"),
    )
    row_urls = {"edit": "settings_app:fee_item_edit", "toggle": "settings_app:fee_item_toggle"}

    def get_queryset(self):
        qs = super().get_queryset().select_related("academic_year")
        year = self.request.GET.get("academic_year")
        if year:
            qs = qs.filter(academic_year_id=year)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_choices"] = {
            "academic_year": list(AcademicYear.objects.order_by("-name").values_list("pk", "name"))
        }
        context["filter_values"] = {
            "academic_year": self.request.GET.get("academic_year", "")
        }
        return context


class FeeItemCreateView(EBSMSCreateView):
    model = FeeItem
    form_class = FeeItemForm
    template_name = "core/form.html"
    success_url = reverse_lazy("settings_app:fee_item_list")
    module_name = "Fee Item"
    module_url_name = "settings_app:fee_item_list"
    extra_breadcrumbs = (("Settings", "settings_app:index"), ("Fee Items", None),)


class FeeItemUpdateView(EBSMSUpdateView):
    model = FeeItem
    form_class = FeeItemForm
    template_name = "core/form.html"
    success_url = reverse_lazy("settings_app:fee_item_list")
    module_name = "Fee Item"
    module_url_name = "settings_app:fee_item_list"
    extra_breadcrumbs = (("Settings", "settings_app:index"), ("Fee Items", None),)


class FeeItemToggleView(ToggleActiveView):
    model = FeeItem
    module_name = "Fee Item"
    list_url_name = "settings_app:fee_item_list"
