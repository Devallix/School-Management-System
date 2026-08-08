"""Forms for the analytics application."""

from django import forms

from academics.models import AcademicYear


class RiskAssessmentForm(forms.Form):
    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all(),
        label="Academic Year",
        empty_label="Select academic year",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
