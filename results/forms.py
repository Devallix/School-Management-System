"""Forms for the results application."""

from django import forms

from academics.models import AcademicYear, ClassRoom, Subject, Term

from .models import Examination, StudentResult


class ExaminationForm(forms.ModelForm):
    class Meta:
        model = Examination
        fields = ["name", "exam_type", "academic_year", "term", "start_date", "end_date"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["academic_year"].queryset = AcademicYear.objects.all().order_by("-name")
        self.fields["term"].queryset = Term.objects.select_related("academic_year").all()


class ResultEntryForm(forms.Form):
    """Per-subject score entry for one student."""

    class_score = forms.DecimalField(
        required=False,
        min_value=0,
        max_value=40,
        max_digits=5,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control form-control-sm score-input", "step": "0.5", "placeholder": "CA (0-40)"}),
        label="",
    )
    exam_score = forms.DecimalField(
        required=False,
        min_value=0,
        max_value=60,
        max_digits=5,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control form-control-sm score-input", "step": "0.5", "placeholder": "Exam (0-60)"}),
        label="",
    )


class ResultEntrySessionForm(forms.Form):
    """Select examination, class, and subject to record results."""

    examination = forms.ModelChoiceField(queryset=Examination.objects.select_related("term", "academic_year").all(), label="Examination")
    class_room = forms.ModelChoiceField(queryset=ClassRoom.objects.select_related("level").all(), label="Class")
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(), label="Subject")


class ResultFilterForm(forms.Form):
    """Filter results list."""

    examination = forms.ModelChoiceField(queryset=Examination.objects.all(), required=False, label="Examination")
    class_room = forms.ModelChoiceField(queryset=ClassRoom.objects.select_related("level").all(), required=False, label="Class")
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(), required=False, label="Subject")


class StudentResultForm(forms.ModelForm):
    """Single result entry used for the simple add/edit form."""

    class Meta:
        model = StudentResult
        fields = ["student", "class_room", "examination", "subject", "class_score", "exam_score"]
        widgets = {
            "class_score": forms.NumberInput(attrs={"step": "0.5"}),
            "exam_score": forms.NumberInput(attrs={"step": "0.5"}),
        }
