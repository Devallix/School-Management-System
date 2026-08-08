"""Tests for the finance application."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear, ClassRoom, SchoolLevel
from students.models import Student, StudentEnrollment

from .models import Expense, FeeInvoice, FeeItem, Payment
from .services import create_invoice, finance_summary, record_payment

User = get_user_model()


class FinanceServicesTests(TestCase):
    """Verify invoice creation and payment recording."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.student = Student.objects.create(admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01")
        cls.tuition = FeeItem.objects.create(name="Tuition", amount=Decimal("500.00"), academic_year=cls.year, is_required=True)
        cls.pta = FeeItem.objects.create(name="PTA Levy", amount=Decimal("50.00"), academic_year=cls.year, is_required=True)

    def test_create_invoice_totals_required_fees(self) -> None:
        invoice = create_invoice(student=self.student, academic_year=self.year, user=self.user)
        self.assertEqual(invoice.total_amount, Decimal("550.00"))
        self.assertRegex(invoice.invoice_number, r"^INV-\d{4}-\d{4}$")
        self.assertEqual(invoice.fee_items.count(), 2)

    def test_create_invoice_custom_items(self) -> None:
        invoice = create_invoice(student=self.student, academic_year=self.year, fee_items=[self.tuition], user=self.user)
        self.assertEqual(invoice.total_amount, Decimal("500.00"))

    def test_record_payment_updates_balance(self) -> None:
        invoice = create_invoice(student=self.student, academic_year=self.year, user=self.user)
        record_payment(invoice=invoice, amount=Decimal("300.00"), method=Payment.Method.CASH, user=self.user)
        invoice.refresh_from_db()
        self.assertEqual(invoice.amount_paid, Decimal("300.00"))
        self.assertEqual(invoice.balance, Decimal("250.00"))
        self.assertEqual(invoice.status, "PARTIAL")

    def test_record_payment_over_payment_rejected(self) -> None:
        invoice = create_invoice(student=self.student, academic_year=self.year, user=self.user)
        with self.assertRaises(ValueError):
            record_payment(invoice=invoice, amount=Decimal("1000.00"), method=Payment.Method.CASH, user=self.user)

    def test_finance_summary(self) -> None:
        invoice = create_invoice(student=self.student, academic_year=self.year, user=self.user)
        record_payment(invoice=invoice, amount=Decimal("550.00"), method=Payment.Method.MOBILE_MONEY, user=self.user)
        Expense.objects.create(title="Electricity", category=Expense.Category.UTILITIES, amount=Decimal("100.00"), expense_date="2025-10-01", recorded_by=self.user)
        summary = finance_summary()
        self.assertEqual(summary["collected"], 550.0)
        self.assertEqual(summary["spent"], 100.0)
        self.assertEqual(summary["balance"], 450.0)


class FinanceViewTests(TestCase):
    """Verify finance pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.student = Student.objects.create(admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01")
        cls.tuition = FeeItem.objects.create(name="Tuition", amount=Decimal("500.00"), academic_year=cls.year, is_required=True)
        cls.invoice = create_invoice(student=cls.student, academic_year=cls.year, user=cls.user)

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_finance_index(self) -> None:
        response = self.client.get(reverse("finance:index"))
        self.assertEqual(response.status_code, 200)

    def test_invoice_list(self) -> None:
        response = self.client.get(reverse("finance:invoice_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama Serwaa")

    def test_invoice_detail(self) -> None:
        response = self.client.get(reverse("finance:invoice_detail", args=[self.invoice.pk]))
        self.assertEqual(response.status_code, 200)

    def test_invoice_add_page_shows_fee_items(self) -> None:
        response = self.client.get(reverse("finance:invoice_add"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tuition")
        self.assertContains(response, "500.00")

    def test_invoice_create(self) -> None:
        response = self.client.post(
            reverse("finance:invoice_add"),
            {"student": self.student.pk, "academic_year": self.year.pk, "due_date": "2025-10-30", "notes": ""},
        )
        if response.status_code != 302:
            print("DBG ERRORS:", response.context["form"].errors if response.context else None)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(FeeInvoice.objects.count(), 1)

    def test_payment_on_invoice(self) -> None:
        url = reverse("finance:invoice_detail", args=[self.invoice.pk])
        response = self.client.post(url, {"amount": "200.00", "method": "CASH", "reference": "REC-001", "paid_by": "Mrs. Serwaa", "paid_on": "2025-10-15"})
        self.assertEqual(response.status_code, 302)
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.amount_paid, Decimal("200.00"))

    def test_expense_add(self) -> None:
        response = self.client.post(
            reverse("finance:expense_add"),
            {"title": "Electricity", "category": "UTILITIES", "amount": "150.00", "expense_date": "2025-10-01", "description": ""},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Expense.objects.filter(title="Electricity").exists())

    def test_finance_export(self) -> None:
        response = self.client.get(reverse("finance:export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
