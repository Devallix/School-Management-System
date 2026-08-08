"""Forms for the finance application."""

from django import forms

from academics.models import AcademicYear
from students.models import Student

from .models import Expense, FeeInvoice, FeeItem, Payment


class FeeItemForm(forms.ModelForm):
    class Meta:
        model = FeeItem
        fields = ["name", "description", "amount", "academic_year", "is_required"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["academic_year"].queryset = AcademicYear.objects.all().order_by("-name")


class InvoiceCreateForm(forms.ModelForm):
    student = forms.ModelChoiceField(queryset=Student.objects.filter(is_active=True).order_by("last_name", "first_name"), label="Student")
    fee_items = forms.ModelMultipleChoiceField(
        queryset=FeeItem.objects.filter(is_active=True),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Fee Items",
    )

    class Meta:
        model = FeeInvoice
        fields = ["student", "academic_year", "due_date", "fee_items", "notes"]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["academic_year"].queryset = AcademicYear.objects.all().order_by("-name")

    def validate_unique(self):
        exclude = self._get_validation_exclusions()
        try:
            self.instance.validate_unique(exclude=exclude)
        except forms.ValidationError:
            pass


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["amount", "method", "reference", "paid_by", "paid_on"]
        widgets = {
            "paid_on": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["amount"].widget.attrs["step"] = "0.01"


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["title", "category", "amount", "expense_date", "description"]
        widgets = {
            "expense_date": forms.DateInput(attrs={"type": "date"}),
        }
