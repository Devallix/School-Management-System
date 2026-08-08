"""Tests for the reports application."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term
from results.models import Examination
from results.services import save_result
from settings_app.models import AcademicConfiguration
from students.models import Student, StudentEnrollment

User = get_user_model()


class ReportViewTests(TestCase):
    """Verify report pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_user(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.term = Term.objects.create(academic_year=cls.year, name="Term 1", start_date="2025-09-01", end_date="2025-12-19", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.maths = Subject.objects.create(name="Mathematics", code="MATH", is_core=True)
        cls.exam = Examination.objects.create(
            name="End of Term 1", exam_type=Examination.Type.EXAMINATION,
            academic_year=cls.year, term=cls.term, start_date="2025-12-08", end_date="2025-12-12",
        )
        cls.student = Student.objects.create(admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01")
        StudentEnrollment.objects.create(student=cls.student, academic_year=cls.year, class_room=cls.classroom)
        cls.classroom.subjects.add(cls.maths)
        save_result(student=cls.student, examination=cls.exam, subject=cls.maths, class_room=cls.classroom, class_score=Decimal("35"), exam_score=Decimal("50"), user=cls.user)

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_report_index(self) -> None:
        response = self.client.get(reverse("reports:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enrollment Report")

    def test_enrollment_report(self) -> None:
        response = self.client.get(reverse("reports:enrollment"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Primary 4")

    def test_enrollment_report_csv(self) -> None:
        response = self.client.get(reverse("reports:enrollment"), {"export": "csv"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])

    def test_attendance_report(self) -> None:
        response = self.client.get(reverse("reports:attendance"), {"class_room": self.classroom.pk, "term": self.term.pk})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama Serwaa")

    def test_directory_report(self) -> None:
        response = self.client.get(reverse("reports:directory"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama Serwaa")

    def test_term_wise_results_first_term_report(self) -> None:
        response = self.client.get(
            reverse("reports:term_wise_results"),
            {"class_room": self.classroom.pk, "academic_year": self.year.pk, "report_type": "first"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "First Term Report")
        self.assertContains(response, "Ama Serwaa")
        self.assertContains(response, "85")

    def test_term_wise_results_cumulative_report(self) -> None:
        response = self.client.get(
            reverse("reports:term_wise_results"),
            {"class_room": self.classroom.pk, "academic_year": self.year.pk, "report_type": "cumulative"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cumulative Report")
        self.assertContains(response, "Ama Serwaa")

    def test_enrollment_report_paginated(self) -> None:
        ClassRoom.objects.bulk_create(
            ClassRoom(level=self.level, name=f"Class {index}", code=f"PC{index}")
            for index in range(26)
        )
        response = self.client.get(reverse("reports:enrollment"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["rows"]), 25)
        self.assertTrue(response.context["page_obj"].has_other_pages)

    def test_attendance_report_paginated(self) -> None:
        students = Student.objects.bulk_create(
            Student(
                admission_number=f"EBS-2025-{index + 2000:04d}",
                first_name=f"Student{index}",
                last_name="Test",
                gender="M",
                date_of_birth="2013-01-01",
            )
            for index in range(26)
        )
        StudentEnrollment.objects.bulk_create(
            StudentEnrollment(student=student, academic_year=self.year, class_room=self.classroom)
            for student in students
        )
        response = self.client.get(
            reverse("reports:attendance"),
            {"class_room": self.classroom.pk, "term": self.term.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["rows"]), 25)
        self.assertTrue(response.context["page_obj"].has_other_pages)

    def test_directory_report_paginated(self) -> None:
        Student.objects.bulk_create(
            Student(
                admission_number=f"EBS-2025-{index + 1000:04d}",
                first_name=f"Student{index}",
                last_name="Test",
                gender="M",
                date_of_birth="2013-01-01",
            )
            for index in range(51)
        )
        response = self.client.get(reverse("reports:directory"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["entries"]), 50)
        self.assertTrue(response.context["page_obj"].has_other_pages)
        response = self.client.get(reverse("reports:directory"), {"page": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["entries"]), 2)

    def test_term_wise_results_paginated(self) -> None:
        students = Student.objects.bulk_create(
            Student(
                admission_number=f"EBS-2025-{index + 3000:04d}",
                first_name=f"Student{index}",
                last_name="Test",
                gender="M",
                date_of_birth="2013-01-01",
            )
            for index in range(26)
        )
        StudentEnrollment.objects.bulk_create(
            StudentEnrollment(student=student, academic_year=self.year, class_room=self.classroom)
            for student in students
        )
        response = self.client.get(
            reverse("reports:term_wise_results"),
            {"class_room": self.classroom.pk, "academic_year": self.year.pk, "report_type": "cumulative"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["rows"]), 25)
        self.assertTrue(response.context["page_obj"].has_other_pages)

    def test_cumulative_report_promoted_to(self) -> None:
        next_level = SchoolLevel.objects.create(name="Junior High School", code="JHS")
        next_class = ClassRoom.objects.create(level=next_level, name="JHS 1", code="J1")
        self.level.next_level = next_level
        self.level.save()

        response = self.client.get(
            reverse(
                "reports:cumulative_report",
                args=[self.student.pk, self.classroom.pk, self.year.pk],
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Promoted To")
        self.assertContains(response, "JHS 1")

    def test_cumulative_report_graduated_at_final_level(self) -> None:
        response = self.client.get(
            reverse(
                "reports:cumulative_report",
                args=[self.student.pk, self.classroom.pk, self.year.pk],
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Promoted To")
        self.assertContains(response, "Graduated")

    def test_cumulative_report_demoted_below_threshold(self) -> None:
        config = AcademicConfiguration.get()
        config.promotion_threshold = Decimal("90.00")
        config.save()

        response = self.client.get(
            reverse(
                "reports:cumulative_report",
                args=[self.student.pk, self.classroom.pk, self.year.pk],
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Promoted To")
        self.assertContains(response, "Demoted")
        self.assertContains(response, "repeats Primary 4")
