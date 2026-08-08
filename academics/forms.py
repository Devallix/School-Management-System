"""Forms for the academics application."""

from django import forms

from .models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term


class AcademicYearForm(forms.ModelForm):
    class Meta:
        model = AcademicYear
        fields = ["name", "start_date", "end_date", "is_current"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "2025/2026"}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "End date cannot be before the start date.")
        return cleaned


class TermForm(forms.ModelForm):
    class Meta:
        model = Term
        fields = ["academic_year", "name", "start_date", "end_date", "is_current"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "First Term"}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "End date cannot be before the start date.")
        return cleaned


class SchoolLevelForm(forms.ModelForm):
    class Meta:
        model = SchoolLevel
        fields = ["name", "code", "next_level"]


class ClassRoomForm(forms.ModelForm):
    class Meta:
        model = ClassRoom
        fields = ["level", "name", "code", "subjects"]
        widgets = {
            "subjects": forms.SelectMultiple(attrs={"class": "form-select", "size": "8"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["subjects"].queryset = Subject.objects.all().order_by("name")


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ["name", "code", "is_core"]
