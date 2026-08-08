"""Forms for the settings application."""

from django import forms
from django.utils.translation import gettext_lazy as _

from academics.models import AcademicYear, Term

from .models import (
    AcademicConfiguration,
    AdmissionNumberConfig,
    EmployeeNumberConfig,
    GradeBand,
    GradeScheme,
    LoginSlide,
    PasswordPolicy,
    SchoolProfile,
    SystemPreference,
    UserPreference,
)


class SchoolProfileForm(forms.ModelForm):
    class Meta:
        model = SchoolProfile
        fields = [
            "school_name",
            "motto",
            "logo",
            "phone_number",
            "email",
            "address",
            "website",
            "current_academic_year",
            "footer_text",
            "report_footer",
            "school_start_time",
        ]
        widgets = {
            "motto": forms.TextInput(attrs={"placeholder": "Knowledge is Light"}),
            "website": forms.URLInput(attrs={"placeholder": "https://"}),
            "school_start_time": forms.TimeInput(attrs={"type": "time"}),
        }


class AcademicConfigurationForm(forms.ModelForm):
    class Meta:
        model = AcademicConfiguration
        fields = [
            "current_term",
            "class_score_max",
            "exam_score_max",
            "pass_mark",
            "promotion_threshold",
            "auto_rollover",
            "attendance_grace_minutes",
        ]
        widgets = {
            "promotion_threshold": forms.NumberInput(attrs={"min": 0, "max": 100, "step": "0.01"}),
        }


class AdmissionNumberConfigForm(forms.ModelForm):
    class Meta:
        model = AdmissionNumberConfig
        fields = ["prefix", "include_year", "starting_number", "digit_padding"]
        widgets = {
            "prefix": forms.TextInput(attrs={"placeholder": "e.g. EBS"}),
            "starting_number": forms.NumberInput(attrs={"min": 1}),
            "digit_padding": forms.NumberInput(attrs={"min": 1}),
        }


class EmployeeNumberConfigForm(forms.ModelForm):
    class Meta:
        model = EmployeeNumberConfig
        fields = ["prefix", "include_year", "starting_number", "digit_padding"]
        widgets = {
            "prefix": forms.TextInput(attrs={"placeholder": "e.g. TCH"}),
            "starting_number": forms.NumberInput(attrs={"min": 1}),
            "digit_padding": forms.NumberInput(attrs={"min": 1}),
        }


class SystemPreferenceForm(forms.ModelForm):
    class Meta:
        model = SystemPreference
        fields = ["key", "value", "value_type", "group", "description", "is_editable"]
        widgets = {
            "key": forms.TextInput(attrs={"placeholder": "e.g. school_opening_time"}),
            "value": forms.TextInput(attrs={"placeholder": "8:00 AM"}),
        }


class UserPreferenceForm(forms.ModelForm):
    class Meta:
        model = UserPreference
        fields = ["theme", "items_per_page", "compact_sidebar", "two_factor_enabled"]
        widgets = {"items_per_page": forms.NumberInput(attrs={"min": 5, "max": 100})}


class PasswordPolicyForm(forms.ModelForm):
    class Meta:
        model = PasswordPolicy
        fields = [
            "min_length",
            "require_uppercase",
            "require_lowercase",
            "require_digit",
            "require_special",
            "max_age_days",
            "history_count",
            "attempts_before_lockout",
            "lockout_minutes",
        ]
        widgets = {
            "min_length": forms.NumberInput(attrs={"min": 4}),
            "max_age_days": forms.NumberInput(attrs={"min": 0}),
            "history_count": forms.NumberInput(attrs={"min": 0}),
            "attempts_before_lockout": forms.NumberInput(attrs={"min": 1}),
            "lockout_minutes": forms.NumberInput(attrs={"min": 1}),
        }


class MaintenanceModeForm(forms.Form):
    enabled = forms.BooleanField(required=False, label="Enable Maintenance Mode")
    message = forms.CharField(
        required=False,
        label="Maintenance Message",
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "The system is under scheduled maintenance."}),
    )


class LoginSlideForm(forms.ModelForm):
    class Meta:
        model = LoginSlide
        fields = ["image", "caption", "order"]
        widgets = {
            "order": forms.NumberInput(attrs={"min": 0}),
            "caption": forms.TextInput(attrs={"placeholder": "e.g. Campus entrance"}),
        }


class LoginSlideIntervalForm(forms.Form):
    interval_seconds = forms.IntegerField(
        min_value=3,
        max_value=120,
        label="Slideshow Duration (seconds)",
        help_text="How long each background image stays on screen before the next one fades in (3–120 seconds).",
        widget=forms.NumberInput(attrs={"min": 3, "max": 120}),
    )


class GradeSchemeForm(forms.ModelForm):
    class Meta:
        model = GradeScheme
        fields = ["name", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. WAEC Standard"}),
        }


class GradeBandForm(forms.ModelForm):
    class Meta:
        model = GradeBand
        fields = ["scheme", "min_score", "max_score", "grade", "remark"]
        widgets = {
            "min_score": forms.NumberInput(attrs={"min": 0, "max": 100, "step": "0.01", "placeholder": "e.g. 85"}),
            "max_score": forms.NumberInput(attrs={"min": 0, "max": 100, "step": "0.01", "placeholder": "e.g. 100"}),
        }

    def clean(self):
        cleaned = super().clean()
        min_score = cleaned.get("min_score")
        max_score = cleaned.get("max_score")
        if min_score is not None and max_score is not None and min_score > max_score:
            self.add_error(
                "max_score",
                "Maximum score must be greater than or equal to the minimum score.",
            )
        if min_score is not None and (min_score < 0 or min_score > 100):
            self.add_error("min_score", "Minimum score must be between 0 and 100.")
        if max_score is not None and (max_score < 0 or max_score > 100):
            self.add_error("max_score", "Maximum score must be between 0 and 100.")
        return cleaned
