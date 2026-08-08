"""Forms for the teachers application."""

from django import forms

from academics.models import AcademicYear, ClassRoom, Subject

from .models import (
    DutyAssignment,
    DutyType,
    Teacher,
    TeacherClassAssignment,
    TeacherDocument,
    TeacherSubjectAssignment,
)


class TeacherForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = [
            "user",
            "first_name",
            "last_name",
            "other_names",
            "gender",
            "date_of_birth",
            "nationality",
            "religion",
            "qualification",
            "specialization",
            "date_of_employment",
            "phone_number",
            "email",
            "address",
            "photo",
            "is_form_teacher",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "date_of_employment": forms.DateInput(attrs={"type": "date"}),
            "gender": forms.Select(choices=Teacher.Gender.choices),
        }


class TeacherClassAssignmentForm(forms.ModelForm):
    class Meta:
        model = TeacherClassAssignment
        fields = ["class_room", "academic_year", "is_form_teacher"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["academic_year"].queryset = AcademicYear.objects.all().order_by("-name")
        self.fields["class_room"].queryset = ClassRoom.objects.select_related("level").all()


class TeacherSubjectAssignmentForm(forms.ModelForm):
    subject = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.all(),
        widget=forms.SelectMultiple(attrs={"size": "8", "class": "form-select"}),
        label="Subjects",
    )

    class Meta:
        model = TeacherSubjectAssignment
        fields = ["subject", "academic_year"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["academic_year"].queryset = AcademicYear.objects.all().order_by("-name")


class TeacherDocumentForm(forms.ModelForm):
    class Meta:
        model = TeacherDocument
        fields = ["title", "document", "description"]


class DutyAssignmentForm(forms.ModelForm):
    """Assign a duty type to a teacher on a day of the week."""

    class Meta:
        model = DutyAssignment
        fields = ["teacher", "day", "duty_type"]
        widgets = {
            "teacher": forms.Select(attrs={"class": "form-select"}),
            "day": forms.Select(attrs={"class": "form-select"}, choices=DutyAssignment.Day.choices),
            "duty_type": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = Teacher.objects.filter(is_active=True)
        self.fields["duty_type"].queryset = DutyType.objects.filter(is_active=True)
        _mark_invalid_fields(self)

    def clean(self):
        cleaned = super().clean()
        teacher = cleaned.get("teacher")
        day = cleaned.get("day")
        duty_type = cleaned.get("duty_type")
        if teacher and day and duty_type:
            duplicate = DutyAssignment.objects.filter(
                teacher=teacher, day=day, duty_type=duty_type
            ).exclude(pk=self.instance.pk)
            if duplicate.exists():
                raise forms.ValidationError(
                    "This teacher already has this duty assigned on that day."
                )
        return cleaned


class DutyTypeForm(forms.ModelForm):
    """Create a new duty type that can be assigned in the duty roster."""

    class Meta:
        model = DutyType
        fields = ["name", "description"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Morning Assembly"}),
            "description": forms.TextInput(attrs={"class": "form-control", "placeholder": "Short description (optional)"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _mark_invalid_fields(self)

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if DutyType.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("A duty with this name already exists.")
        return name


def _mark_invalid_fields(form) -> None:
    """Add the Bootstrap ``is-invalid`` class to fields that have errors."""
    if not form.is_bound or not form.errors:
        return
    for name in form.errors:
        field = form.fields.get(name)
        if field is None:
            continue
        css = field.widget.attrs.get("class", "")
        if "is-invalid" not in css:
            field.widget.attrs["class"] = f"{css} is-invalid".strip()
