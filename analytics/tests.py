"""Tests for the analytics application."""

from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term
from attendance.models import AttendanceRecord
from core.models import AuditLog
from finance.models import Expense, FeeInvoice, Payment
from results.models import Examination, StudentResult
from students.models import Student, StudentEnrollment

from .models import StudentRiskFlag
from .services import (
    AnalyticsService,
    RecommendationEngine,
    StudentRiskPrediction,
    generate_risk_flags,
)

User = get_user_model()


class AnalyticsServiceTests(TestCase):
    """Verify cross-module aggregation queries."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-08-31", is_current=True)
        cls.term = Term.objects.create(academic_year=cls.year, name="Term 1", start_date="2025-09-01", end_date="2025-12-19", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRY")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.maths = Subject.objects.create(name="Mathematics", code="MTH")
        cls.english = Subject.objects.create(name="English", code="ENG")

        cls.student_a = Student.objects.create(
            admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01"
        )
        cls.student_b = Student.objects.create(
            admission_number="EBS-2025-0002", first_name="Kofi", last_name="Mensah", gender="M", date_of_birth="2012-05-15"
        )
        StudentEnrollment.objects.create(student=cls.student_a, academic_year=cls.year, class_room=cls.classroom)
        StudentEnrollment.objects.create(student=cls.student_b, academic_year=cls.year, class_room=cls.classroom)

        today = date.today()
        AttendanceRecord.objects.create(
            student=cls.student_a, class_room=cls.classroom, academic_year=cls.year,
            date=today - timedelta(days=1), status=AttendanceRecord.Status.PRESENT,
        )
        AttendanceRecord.objects.create(
            student=cls.student_a, class_room=cls.classroom, academic_year=cls.year,
            date=today, status=AttendanceRecord.Status.ABSENT,
        )
        AttendanceRecord.objects.create(
            student=cls.student_b, class_room=cls.classroom, academic_year=cls.year,
            date=today, status=AttendanceRecord.Status.PRESENT,
        )

        exam = Examination.objects.create(
            name="End of Term Exam", academic_year=cls.year, term=cls.term,
            start_date="2025-12-01", end_date="2025-12-12",
        )
        StudentResult.objects.create(
            student=cls.student_a, examination=exam, subject=cls.maths, class_room=cls.classroom,
            class_score=Decimal("35"), exam_score=Decimal("50"), total_score=Decimal("85"),
        )
        StudentResult.objects.create(
            student=cls.student_a, examination=exam, subject=cls.english, class_room=cls.classroom,
            class_score=Decimal("30"), exam_score=Decimal("40"), total_score=Decimal("70"),
        )
        StudentResult.objects.create(
            student=cls.student_b, examination=exam, subject=cls.maths, class_room=cls.classroom,
            class_score=Decimal("15"), exam_score=Decimal("10"), total_score=Decimal("25"),
        )

        cls.invoice = FeeInvoice.objects.create(
            student=cls.student_a, academic_year=cls.year, invoice_number="INV-2025-0001",
            due_date="2025-10-15", total_amount=Decimal("550"), amount_paid=Decimal("300"),
        )
        Payment.objects.create(invoice=cls.invoice, amount=Decimal("300"), method=Payment.Method.CASH, paid_on=today)
        Expense.objects.create(
            title="Electricity bill", category=Expense.Category.UTILITIES,
            amount=Decimal("250"), expense_date=today, description="School utility bill",
        )

    def test_school_overview(self) -> None:
        overview = AnalyticsService.school_overview()
        self.assertEqual(overview["students"], 2)
        self.assertEqual(overview["classes"], 1)
        self.assertGreater(overview["collected"], 0)
        self.assertAlmostEqual(overview["outstanding"], 250.0)

    def test_enrollment_by_year(self) -> None:
        data = AnalyticsService.enrollment_by_year()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["label"], "2025/2026")
        self.assertEqual(data[0]["value"], 2)

    def test_students_by_gender(self) -> None:
        data = {row["label"]: row["value"] for row in AnalyticsService.students_by_gender()}
        self.assertEqual(data["Female"], 1)
        self.assertEqual(data["Male"], 1)

    def test_class_population(self) -> None:
        data = AnalyticsService.class_population(self.year)
        self.assertEqual(data[0]["label"], "Primary 4")
        self.assertEqual(data[0]["value"], 2)

    def test_attendance_trend(self) -> None:
        data = AnalyticsService.attendance_trend(days=7, academic_year=self.year)
        self.assertTrue(data)
        self.assertEqual(sum(row["absent"] for row in data), 1)

    def test_attendance_by_class(self) -> None:
        data = AnalyticsService.attendance_by_class(self.year)
        self.assertEqual(len(data), 1)
        self.assertAlmostEqual(data[0]["value"], 66.7, delta=0.1)

    def test_attendance_overview(self) -> None:
        overview = AnalyticsService.attendance_overview()
        self.assertEqual(overview["total"], 3)
        self.assertEqual(overview["present"], 2)
        self.assertEqual(overview["absent"], 1)

    def test_subject_averages(self) -> None:
        data = {row["label"]: row["value"] for row in AnalyticsService.subject_averages(self.term)}
        self.assertAlmostEqual(data["Mathematics"], 55.0, delta=0.1)
        self.assertAlmostEqual(data["English"], 70.0, delta=0.1)

    def test_class_performance(self) -> None:
        data = AnalyticsService.class_performance(self.year)
        self.assertEqual(data[0]["label"], "Primary 4")
        self.assertAlmostEqual(data[0]["value"], 60.0, delta=0.1)

    def test_top_students(self) -> None:
        data = AnalyticsService.top_students(self.term)
        self.assertEqual(data[0]["name"], "Ama Serwaa")
        self.assertAlmostEqual(data[0]["total"], 155.0, delta=0.1)

    def test_collections_by_month(self) -> None:
        data = AnalyticsService.collections_by_month()
        self.assertTrue(data)
        self.assertGreaterEqual(data[-1]["value"], 300.0)

    def test_expense_breakdown(self) -> None:
        data = {row["label"]: row["value"] for row in AnalyticsService.expense_breakdown()}
        self.assertAlmostEqual(data["Utilities"], 250.0)

    def test_outstanding_balances(self) -> None:
        data = AnalyticsService.outstanding_balances()
        self.assertEqual(data[0]["invoice_number"], "INV-2025-0001")
        self.assertAlmostEqual(data[0]["balance"], 250.0)


class RiskPredictionTests(TestCase):
    """Verify rule-based risk assessment."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-08-31", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRY")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.student = Student.objects.create(
            admission_number="EBS-2025-0003", first_name="Adwoa", last_name="Owusu", gender="F", date_of_birth="2013-03-03"
        )
        StudentEnrollment.objects.create(student=cls.student, academic_year=cls.year, class_room=cls.classroom)

    def test_attendance_rate_full(self) -> None:
        today = date.today()
        for offset in range(3):
            AttendanceRecord.objects.create(
                student=self.student, class_room=self.classroom, academic_year=self.year,
                date=today - timedelta(days=offset), status=AttendanceRecord.Status.PRESENT,
            )
        self.assertEqual(StudentRiskPrediction.attendance_rate(self.student, self.year), 100.0)

    def test_average_score_empty(self) -> None:
        self.assertEqual(StudentRiskPrediction.average_score(self.student, self.year), 0.0)

    def test_assess_low_risk(self) -> None:
        today = date.today()
        AttendanceRecord.objects.create(
            student=self.student, class_room=self.classroom, academic_year=self.year,
            date=today, status=AttendanceRecord.Status.PRESENT,
        )
        assessment = StudentRiskPrediction.assess(self.student, self.year)
        self.assertEqual(assessment["level"], StudentRiskFlag.Level.LOW)

    def test_assess_high_risk(self) -> None:
        today = date.today()
        for offset in range(4):
            AttendanceRecord.objects.create(
                student=self.student, class_room=self.classroom, academic_year=self.year,
                date=today - timedelta(days=offset), status=AttendanceRecord.Status.ABSENT,
            )
        assessment = StudentRiskPrediction.assess(self.student, self.year)
        self.assertEqual(assessment["level"], StudentRiskFlag.Level.HIGH)
        self.assertIn("Very low attendance", assessment["flags"])

    def test_generate_risk_flags(self) -> None:
        user = User.objects.create_user(username="head", password="StrongPass123!")
        count = generate_risk_flags(academic_year=self.year, user=user)
        self.assertEqual(count, 1)
        flag = StudentRiskFlag.objects.get(student=self.student, academic_year=self.year)
        self.assertEqual(flag.level, StudentRiskFlag.Level.LOW)
        self.assertTrue(AuditLog.objects.filter(model_name="StudentRiskFlag").exists())

    def test_recommendation_engine(self) -> None:
        StudentRiskFlag.objects.create(
            student=self.student, academic_year=self.year,
            level=StudentRiskFlag.Level.HIGH, recommendations="Schedule a guardian meeting.",
        )
        recommendations = RecommendationEngine.recommend_for(self.student, self.year)
        self.assertIn("urgent academic support required", recommendations[0])


class AnalyticsViewTests(TestCase):
    """Verify analytics pages render and risk workflow functions."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-08-31", is_current=True)
        cls.term = Term.objects.create(academic_year=cls.year, name="Term 1", start_date="2025-09-01", end_date="2025-12-19", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRY")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.student = Student.objects.create(
            admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01"
        )
        StudentEnrollment.objects.create(student=cls.student, academic_year=cls.year, class_room=cls.classroom)

    def setUp(self) -> None:
        self.client.login(username="admin", password="StrongPass123!")

    def test_index_requires_login(self) -> None:
        self.client.logout()
        response = self.client.get(reverse("analytics:index"))
        self.assertEqual(response.status_code, 302)

    def test_index_renders(self) -> None:
        response = self.client.get(reverse("analytics:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Analytics")

    def test_section_pages_render(self) -> None:
        for name in ["academic", "attendance", "finance"]:
            with self.subTest(name=name):
                response = self.client.get(reverse(f"analytics:{name}"))
                self.assertEqual(response.status_code, 200)

    def test_risk_assess_all(self) -> None:
        url = reverse("analytics:risk_assess")
        response = self.client.post(url, {"academic_year": self.year.pk, "action": "assess_all"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(StudentRiskFlag.objects.filter(academic_year=self.year).count(), 1)

    def test_risk_assess_one(self) -> None:
        url = reverse("analytics:risk_assess")
        response = self.client.post(
            url,
            {"academic_year": self.year.pk, "student_id": self.student.pk, "action": "assess_one"},
        )
        self.assertEqual(response.status_code, 302)
        flag = StudentRiskFlag.objects.get(student=self.student, academic_year=self.year)
        self.assertEqual(flag.level, StudentRiskFlag.Level.LOW)

    def test_risk_list_and_detail(self) -> None:
        flag = StudentRiskFlag.objects.create(
            student=self.student, academic_year=self.year,
            level=StudentRiskFlag.Level.MEDIUM, flags="Low attendance",
            recommendations="Engage the guardian.",
        )
        response = self.client.get(reverse("analytics:risk_list"))
        self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse("analytics:risk_detail", args=[flag.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Engage the guardian.")

    def test_risk_export_csv(self) -> None:
        StudentRiskFlag.objects.create(
            student=self.student, academic_year=self.year,
            level=StudentRiskFlag.Level.LOW, flags="None",
        )
        response = self.client.get(reverse("analytics:risk_export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertContains(response, "Risk Level")
