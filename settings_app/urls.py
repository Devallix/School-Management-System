"""URL configuration for the settings application."""

from django.urls import path

from . import views

app_name = "settings_app"

urlpatterns = [
    path("", views.SettingsIndexView.as_view(), name="index"),
    path("profile/", views.SchoolProfileView.as_view(), name="profile"),
    path("academic/", views.AcademicConfigView.as_view(), name="academic"),
    path("admission-numbering/", views.AdmissionNumberConfigView.as_view(), name="admission_numbering"),
    path("employee-numbering/", views.EmployeeNumberConfigView.as_view(), name="employee_numbering"),
    path("preferences/", views.PreferenceListView.as_view(), name="preferences"),
    path("preferences/add/", views.PreferenceCreateView.as_view(), name="preference_add"),
    path("preferences/<int:pk>/edit/", views.PreferenceUpdateView.as_view(), name="preference_edit"),
    path("preferences/<int:pk>/toggle/", views.preference_toggle, name="preference_toggle"),
    path("user-preferences/", views.UserPreferenceView.as_view(), name="user_preferences"),
    path("password-policy/", views.PasswordPolicyView.as_view(), name="password_policy"),
    path("login-activity/", views.LoginActivityListView.as_view(), name="login_activity"),
    path("login-activity/export/", views.login_activity_export, name="login_activity_export"),
    path("audit-logs/", views.AuditLogListView.as_view(), name="audit_logs"),
    path("audit-logs/export/", views.audit_log_export, name="audit_log_export"),
    path("backups/", views.BackupListView.as_view(), name="backups"),
    path("backups/create/", views.backup_create, name="backup_create"),
    path("backups/<int:pk>/download/", views.backup_download, name="backup_download"),
    path("backups/<int:pk>/restore/", views.backup_restore, name="backup_restore"),
    path("maintenance/", views.MaintenanceView.as_view(), name="maintenance"),
    path("health/", views.HealthView.as_view(), name="health"),
    path("login-slides/", views.LoginSlideListView.as_view(), name="login_slides"),
    path("login-slides/add/", views.LoginSlideCreateView.as_view(), name="login_slide_add"),
    path("login-slides/<int:pk>/edit/", views.LoginSlideUpdateView.as_view(), name="login_slide_edit"),
    path("login-slides/<int:pk>/toggle/", views.login_slide_toggle, name="login_slide_toggle"),
    path("login-slides/<int:pk>/delete/", views.login_slide_delete, name="login_slide_delete"),
    path("login-slides/interval/", views.login_slide_interval_update, name="login_slide_interval"),
    path("grading/", views.GradeSchemeListView.as_view(), name="grading"),
    path("grading/schemes/add/", views.GradeSchemeCreateView.as_view(), name="grade_scheme_add"),
    path("grading/schemes/<int:pk>/edit/", views.GradeSchemeUpdateView.as_view(), name="grade_scheme_edit"),
    path("grading/schemes/<int:pk>/activate/", views.grade_scheme_activate, name="grade_scheme_activate"),
    path("grading/bands/add/", views.GradeBandCreateView.as_view(), name="grade_band_add"),
    path("grading/bands/<int:pk>/edit/", views.GradeBandUpdateView.as_view(), name="grade_band_edit"),
    path("grading/bands/<int:pk>/delete/", views.grade_band_delete, name="grade_band_delete"),
    path("fee-items/", views.FeeItemListView.as_view(), name="fee_item_list"),
    path("fee-items/add/", views.FeeItemCreateView.as_view(), name="fee_item_add"),
    path("fee-items/<int:pk>/edit/", views.FeeItemUpdateView.as_view(), name="fee_item_edit"),
    path("fee-items/<int:pk>/toggle/", views.FeeItemToggleView.as_view(), name="fee_item_toggle"),
]
