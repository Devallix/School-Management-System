"""Forms for the attendance application."""

from django import forms

from academics.models import ClassRoom, Term

from .models import AttendanceRecord


def teacher_class_queryset(user):
    """Classes a user may take attendance for.

    Superusers and staff without a linked teacher profile may pick any class;
    teachers are limited to the classes they are assigned to in the current
    academic year.
    """
    qs = ClassRoom.objects.select_related("level").all()
    if user is None or user.is_superuser:
        return qs
    teacher = getattr(user, "teacher_profile", None)
    if teacher is None:
        return qs
    from academics.services import get_current_academic_year

    year = get_current_academic_year()
    assignments = teacher.class_assignments.all()
    if year:
        assignments = assignments.filter(academic_year=year)
    class_ids = list(assignments.values_list("class_room_id", flat=True))
    return ClassRoom.objects.filter(pk__in=class_ids).select_related("level")


class AttendanceEntryForm(forms.Form):
    """Per-student attendance entry used within the take-attendance formset."""

    status = forms.ChoiceField(
        choices=AttendanceRecord.Status.choices,
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
        label="",
    )
    check_in_time = forms.TimeField(
        required=False,
        widget=forms.TimeInput(attrs={"type": "time", "class": "form-control form-control-sm"}),
        label="",
    )
    remarks = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Remarks (optional)"}),
        label="",
    )


AttendanceEntryFormSet = forms.formset_factory(AttendanceEntryForm, extra=0)


class AttendanceSessionForm(forms.Form):
    """Select class and date to take attendance."""

    class_room = forms.ModelChoiceField(queryset=ClassRoom.objects.select_related("level").all(), label="Class")
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}), label="Date")

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.fields["class_room"].queryset = teacher_class_queryset(user)
        if self.is_bound and not self["date"].value():
            self.fields["date"].initial = None


class AttendanceFilterForm(forms.Form):
    """Filter attendance records by class, term, status, and date range."""

    class_room = forms.ModelChoiceField(queryset=ClassRoom.objects.select_related("level").all(), required=False, label="Class")
    term = forms.ModelChoiceField(queryset=Term.objects.all(), required=False, label="Term")
    status = forms.ChoiceField(choices=[("", "All")] + list(AttendanceRecord.Status.choices), required=False, label="Status")
    date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}), label="Date")
