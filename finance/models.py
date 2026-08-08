"""Models for the finance application."""

from datetime import date

from django.conf import settings
from django.db import models

from academics.models import AcademicYear
from core.models import BaseModel


class FeeItem(BaseModel):
    """A chargeable fee item, e.g. Tuition, PTA Levy."""

    name = models.CharField(max_length=150, verbose_name="Fee Name")
    description = models.CharField(max_length=255, blank=True, verbose_name="Description")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Amount (GHS)")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="fee_items", verbose_name="Academic Year")
    is_required = models.BooleanField(default=True, verbose_name="Required for All Students")

    class Meta:
        ordering = ["name"]
        unique_together = ("name", "academic_year")
        verbose_name = "Fee Item"
        verbose_name_plural = "Fee Items"

    def __str__(self) -> str:
        return f"{self.name} (GHS {self.amount})"


class FeeInvoice(BaseModel):
    """An invoice raised for a student covering fee items in an academic year."""

    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="invoices", verbose_name="Student")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name="invoices", verbose_name="Academic Year")
    invoice_number = models.CharField(max_length=30, unique=True, verbose_name="Invoice Number")
    issue_date = models.DateField(default=date.today, verbose_name="Issue Date")
    due_date = models.DateField(verbose_name="Due Date")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Total Amount (GHS)")
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Amount Paid (GHS)")
    fee_items = models.ManyToManyField(FeeItem, blank=True, related_name="invoices", verbose_name="Fee Items")
    notes = models.CharField(max_length=255, blank=True, verbose_name="Notes")

    class Meta:
        ordering = ["-issue_date"]
        unique_together = ("student", "academic_year")
        verbose_name = "Fee Invoice"
        verbose_name_plural = "Fee Invoices"

    def __str__(self) -> str:
        return f"{self.invoice_number} - {self.student}"

    @property
    def balance(self) -> float:
        return float(self.total_amount - self.amount_paid)

    @property
    def status(self) -> str:
        if self.amount_paid >= self.total_amount:
            return "PAID"
        if self.amount_paid > 0:
            return "PARTIAL"
        return "OVERDUE" if date.today() > self.due_date else "UNPAID"


class Payment(BaseModel):
    """A payment made against an invoice."""

    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        MOBILE_MONEY = "MOMO", "Mobile Money"
        BANK = "BANK", "Bank Transfer"
        OTHER = "OTHER", "Other"

    invoice = models.ForeignKey(FeeInvoice, on_delete=models.CASCADE, related_name="payments", verbose_name="Invoice")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Amount (GHS)")
    method = models.CharField(max_length=10, choices=Method.choices, default=Method.CASH, verbose_name="Payment Method")
    reference = models.CharField(max_length=50, blank=True, verbose_name="Reference / Receipt No")
    paid_by = models.CharField(max_length=150, blank=True, verbose_name="Paid By")
    paid_on = models.DateField(default=date.today, verbose_name="Payment Date")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_payments",
        verbose_name="Recorded By",
    )

    class Meta:
        ordering = ["-paid_on"]
        verbose_name = "Payment"
        verbose_name_plural = "Payments"

    def __str__(self) -> str:
        return f"{self.invoice} - GHS {self.amount} ({self.paid_on})"


class Expense(BaseModel):
    """A school expense or spending entry."""

    class Category(models.TextChoices):
        SALARIES = "SALARIES", "Salaries"
        UTILITIES = "UTILITIES", "Utilities"
        SUPPLIES = "SUPPLIES", "Supplies & Materials"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        TRANSPORT = "TRANSPORT", "Transport"
        OTHER = "OTHER", "Other"

    title = models.CharField(max_length=150, verbose_name="Title")
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER, verbose_name="Category")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Amount (GHS)")
    expense_date = models.DateField(default=date.today, verbose_name="Expense Date")
    description = models.TextField(blank=True, verbose_name="Description")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_expenses",
        verbose_name="Recorded By",
    )

    class Meta:
        ordering = ["-expense_date"]
        verbose_name = "Expense"
        verbose_name_plural = "Expenses"

    def __str__(self) -> str:
        return f"{self.title} - GHS {self.amount}"
