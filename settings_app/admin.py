"""Admin configuration for the settings application."""

from django.contrib import admin

from .models import (
    AcademicConfiguration,
    AdmissionNumberConfig,
    BackupRecord,
    EmployeeNumberConfig,
    LoginActivity,
    PasswordPolicy,
    SchoolProfile,
    SystemPreference,
    UserPreference,
)


@admin.register(SchoolProfile)
class SchoolProfileAdmin(admin.ModelAdmin):
    list_display = ("school_name", "email", "phone_number", "website")


@admin.register(AcademicConfiguration)
class AcademicConfigurationAdmin(admin.ModelAdmin):
    list_display = ("class_score_max", "exam_score_max", "pass_mark", "promotion_threshold", "auto_rollover")


@admin.register(AdmissionNumberConfig)
class AdmissionNumberConfigAdmin(admin.ModelAdmin):
    list_display = ("prefix", "include_year", "starting_number", "digit_padding")


@admin.register(EmployeeNumberConfig)
class EmployeeNumberConfigAdmin(admin.ModelAdmin):
    list_display = ("prefix", "include_year", "starting_number", "digit_padding")


@admin.register(SystemPreference)
class SystemPreferenceAdmin(admin.ModelAdmin):
    list_display = ("key", "value", "value_type", "group", "is_editable")
    list_filter = ("group", "value_type", "is_editable")
    search_fields = ("key", "description")


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "theme", "items_per_page", "compact_sidebar", "two_factor_enabled")
    search_fields = ("user__username", "user__first_name", "user__last_name")


@admin.register(PasswordPolicy)
class PasswordPolicyAdmin(admin.ModelAdmin):
    list_display = ("min_length", "require_uppercase", "require_digit", "max_age_days", "attempts_before_lockout")


@admin.register(LoginActivity)
class LoginActivityAdmin(admin.ModelAdmin):
    list_display = ("username_attempt", "user", "status", "ip_address", "attempted_at")
    list_filter = ("status", "attempted_at")
    search_fields = ("username_attempt", "user__username", "ip_address")


@admin.register(BackupRecord)
class BackupRecordAdmin(admin.ModelAdmin):
    list_display = ("filename", "status", "size_bytes", "created_by", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("filename", "notes")
