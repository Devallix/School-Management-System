"""Forms for the library application."""

from django import forms

from students.models import Student
from teachers.models import Teacher

from .models import Author, Book, BookCategory, BookInventory, BookIssue, LibraryMember, Publisher
from .services import DEFAULT_LOAN_DAYS


class BookCategoryForm(forms.ModelForm):
    class Meta:
        model = BookCategory
        fields = ["name", "description"]


class AuthorForm(forms.ModelForm):
    class Meta:
        model = Author
        fields = ["first_name", "last_name", "nationality", "biography"]


class PublisherForm(forms.ModelForm):
    class Meta:
        model = Publisher
        fields = ["name", "address", "phone_number", "email"]


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            "title",
            "isbn",
            "category",
            "authors",
            "publisher",
            "publication_year",
            "language",
            "shelf_location",
            "cover",
            "description",
        ]
        widgets = {
            "publication_year": forms.NumberInput(attrs={"min": 1900, "max": 2100}),
        }


class BookInventoryForm(forms.ModelForm):
    class Meta:
        model = BookInventory
        fields = ["book", "acquisition_date", "condition"]
        widgets = {
            "acquisition_date": forms.DateInput(attrs={"type": "date"}),
        }


class LibraryMemberForm(forms.ModelForm):
    student = forms.ModelChoiceField(
        queryset=Student.objects.filter(is_active=True).order_by("last_name", "first_name"),
        required=False,
        label="Student",
    )
    teacher = forms.ModelChoiceField(
        queryset=Teacher.objects.filter(is_active=True).order_by("last_name", "first_name"),
        required=False,
        label="Teacher",
    )

    class Meta:
        model = LibraryMember
        fields = ["member_type", "student", "teacher", "expiry_date"]
        widgets = {
            "expiry_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        member_type = cleaned.get("member_type")
        if member_type == LibraryMember.MemberType.STUDENT and not cleaned.get("student"):
            raise forms.ValidationError("Select a student for a student membership.")
        if member_type == LibraryMember.MemberType.TEACHER and not cleaned.get("teacher"):
            raise forms.ValidationError("Select a teacher for a teacher membership.")
        return cleaned


class BookIssueForm(forms.Form):
    """Issue a specific available book copy to a member."""

    member = forms.ModelChoiceField(
        queryset=LibraryMember.objects.filter(is_active=True).order_by("-joined_on"),
        label="Member",
    )
    copy = forms.ModelChoiceField(
        queryset=BookInventory.objects.select_related("book")
        .filter(status=BookInventory.Status.AVAILABLE, is_active=True)
        .order_by("copy_code"),
        label="Book Copy",
        empty_label="Select an available copy",
    )
    due_days = forms.IntegerField(initial=DEFAULT_LOAN_DAYS, min_value=1, max_value=60, label="Loan Duration (days)")
