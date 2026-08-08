"""Forms for the reports application."""

from django import forms
from django.db import models

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Term


class YearLevelReportForm(forms.Form):
    """Filter for the enrollment report."""

    academic_year = forms.ModelChoiceField(queryset=AcademicYear.objects.all().order_by("-name"), label="Academic Year")
    level = forms.ModelChoiceField(queryset=SchoolLevel.objects.all(), required=False, label="Level (optional)")


class ClassTermReportForm(forms.Form):
    """Filter for attendance and results reports."""

    class_room = forms.ModelChoiceField(queryset=ClassRoom.objects.select_related("level").all(), label="Class")
    term = forms.ModelChoiceField(queryset=Term.objects.select_related("academic_year").all(), required=False, label="Term (optional)")


class TermResultReportForm(forms.Form):
    """Filter for the term-wise results page."""

    class ReportType(models.TextChoices):
        FIRST = "first", "First Term Report"
        SECOND = "second", "Second Term Report"
        THIRD = "third", "Third Term Report"
        CUMULATIVE = "cumulative", "Cumulative Report"

    class_room = forms.ModelChoiceField(
        queryset=ClassRoom.objects.select_related("level").all(),
        label="Class",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all().order_by("-name"),
        label="Academic Year",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    term = forms.ModelChoiceField(
        queryset=Term.objects.select_related("academic_year").all().order_by("-academic_year__start_date", "start_date"),
        required=False,
        label="Term",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    report_type = forms.ChoiceField(
        choices=ReportType.choices,
        initial=ReportType.CUMULATIVE,
        label="Report Type",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
