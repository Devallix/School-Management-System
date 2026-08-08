"""Forms for the students application."""

from django import forms

from academics.models import AcademicYear, ClassRoom, Subject, Term

from .models import (
    AdmissionApplication,
    Guardian,
    Student,
    StudentDocument,
    StudentEnrollment,
    StudentGuardian,
    StudentSubject,
)


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            "first_name",
            "last_name",
            "other_names",
            "gender",
            "date_of_birth",
            "nationality",
            "place_of_birth",
            "religion",
            "address",
            "photo",
            "medical_info",
            "emergency_contact_name",
            "emergency_contact_phone",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "gender": forms.Select(choices=Student.Gender.choices),
        }


class GuardianForm(forms.ModelForm):
    class Meta:
        model = Guardian
        fields = ["first_name", "last_name", "gender", "phone_number", "email", "address", "occupation", "photo"]


class GuardianCreateForm(GuardianForm):
    student = forms.ModelChoiceField(
        queryset=Student.objects.order_by("last_name", "first_name"),
        required=False,
        label="Associate Student",
        help_text="Optional: link this guardian to a student. Search by name or admission number.",
        widget=forms.Select(attrs={"class": "select2"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].label_from_instance = lambda obj: f"{obj.get_full_name} ({obj.admission_number})"


class AdmissionApplicationForm(forms.ModelForm):
    class Meta:
        model = AdmissionApplication
        fields = [
            "first_name",
            "last_name",
            "gender",
            "date_of_birth",
            "address",
            "previous_school",
            "requested_level",
            "requested_class",
            "guardian_name",
            "guardian_phone",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "gender": forms.Select(choices=AdmissionApplication.Gender.choices),
        }


class AdmissionStatusForm(forms.ModelForm):
    class Meta:
        model = AdmissionApplication
        fields = ["status"]


class StudentEnrollmentForm(forms.ModelForm):
    class Meta:
        model = StudentEnrollment
        fields = ["academic_year", "class_room", "term"]
        widgets = {
            "class_room": forms.Select(attrs={"class": "form-select"}),
            "academic_year": forms.Select(attrs={"class": "form-select"}),
            "term": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["academic_year"].queryset = AcademicYear.objects.all().order_by("-name")
        self.fields["class_room"].queryset = ClassRoom.objects.select_related("level").all()
        self.fields["term"].required = False
        self.fields["term"].queryset = Term.objects.select_related("academic_year").order_by("academic_year", "start_date")


class StudentGuardianForm(forms.ModelForm):
    class Meta:
        model = StudentGuardian
        fields = ["guardian", "relationship", "is_primary"]


class StudentGuardianQuickForm(forms.Form):
    name = forms.CharField(
        max_length=200,
        label="Full Name",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Kofi Mensah"}),
    )
    relationship = forms.ChoiceField(
        choices=StudentGuardian.Relationship.choices,
        initial=StudentGuardian.Relationship.GUARDIAN,
    )
    phone_number = forms.CharField(
        max_length=20,
        label="Phone Number",
        widget=forms.TextInput(attrs={"placeholder": "e.g. 024 123 4567"}),
    )


class StudentImportForm(forms.Form):
    file = forms.FileField(
        label="Excel File",
        help_text=(
            "Upload an .xlsx workbook with a header row containing at least "
            "First Name and Last Name. Optional columns: Other Names, Gender "
            "(M/F), Date of Birth (YYYY-MM-DD), Admission Number, Nationality, "
            "Religion, Address."
        ),
        widget=forms.FileInput(attrs={"accept": ".xlsx"}),
    )


class StudentEnrollmentImportForm(forms.Form):
    """Select a class/year/term and bulk import + enroll students from Excel."""

    class_room = forms.ModelChoiceField(
        queryset=ClassRoom.objects.select_related("level").filter(is_active=True).order_by("level", "name"),
        label="Class",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all().order_by("-name"),
        label="Academic Year",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    term = forms.ModelChoiceField(
        queryset=Term.objects.none(),
        label="Term",
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    file = forms.FileField(
        label="Excel File",
        help_text=(
            "Upload an .xlsx workbook with a header row containing at least "
            "First Name and Last Name. Optional columns: Other Names, Gender "
            "(M/F), Date of Birth (YYYY-MM-DD), Admission Number, Nationality, "
            "Religion, Address. Imported students are enrolled into the "
            "selected class for the chosen academic year."
        ),
        widget=forms.FileInput(attrs={"accept": ".xlsx"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        year_id = self.data.get("academic_year") or self.initial.get("academic_year")
        if year_id:
            self.fields["term"].queryset = (
                Term.objects.select_related("academic_year")
                .filter(academic_year_id=year_id)
                .order_by("start_date")
            )
        else:
            self.fields["term"].queryset = Term.objects.none()


class StudentDocumentForm(forms.ModelForm):
    class Meta:
        model = StudentDocument
        fields = ["title", "document", "description"]


class StudentSubjectForm(forms.ModelForm):
    class Meta:
        model = StudentSubject
        fields = ["academic_year", "subject"]
        widgets = {
            "academic_year": forms.Select(attrs={"class": "form-select"}),
            "subject": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["academic_year"].queryset = AcademicYear.objects.all().order_by("-name")
        self.fields["subject"].queryset = Subject.objects.all().order_by("name")
