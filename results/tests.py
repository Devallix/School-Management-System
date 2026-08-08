"""Tests for the results application."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term
from settings_app.models import GradeBand, GradeScheme
from students.models import Student, StudentEnrollment

from .models import Examination, StudentResult
from .services import class_rankings, compute_grade, save_result, student_term_results

User = get_user_model()


class ResultServicesTests(TestCase):
    """Verify grade computation and result saving."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.term = Term.objects.create(academic_year=cls.year, name="Term 1", start_date="2025-09-01", end_date="2025-12-19", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.maths = Subject.objects.create(name="Mathematics", code="MATH", is_core=True)
        cls.english = Subject.objects.create(name="English", code="ENG", is_core=True)
        cls.exam = Examination.objects.create(
            name="End of Term 1 Examination", exam_type=Examination.Type.EXAMINATION,
            academic_year=cls.year, term=cls.term, start_date="2025-12-08", end_date="2025-12-12",
        )
        cls.student_a = Student.objects.create(admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01")
        cls.student_b = Student.objects.create(admission_number="EBS-2025-0002", first_name="Kwesi", last_name="Osei", gender="M", date_of_birth="2013-02-02")
        StudentEnrollment.objects.create(student=cls.student_a, academic_year=cls.year, class_room=cls.classroom)
        StudentEnrollment.objects.create(student=cls.student_b, academic_year=cls.year, class_room=cls.classroom)
        cls.scheme = GradeScheme.objects.create(name="Test Scheme", is_active=True)
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("80"), max_score=Decimal("100"), grade="A1", remark="Excellent")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("70"), max_score=Decimal("80"), grade="B2", remark="Very Good")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("60"), max_score=Decimal("70"), grade="C4", remark="Good")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("50"), max_score=Decimal("60"), grade="D7", remark="Credit")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("40"), max_score=Decimal("50"), grade="E8", remark="Pass")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("0"), max_score=Decimal("40"), grade="F9", remark="Fail")

    def test_compute_grade(self) -> None:
        self.assertEqual(compute_grade(Decimal("85"))[0], "A1")
        self.assertEqual(compute_grade(Decimal("75"))[0], "B2")
        self.assertEqual(compute_grade(Decimal("65"))[0], "C4")
        self.assertEqual(compute_grade(Decimal("45"))[0], "E8")
        self.assertEqual(compute_grade(Decimal("20"))[0], "F9")

    def test_save_result_computes_total_and_grade(self) -> None:
        result = save_result(
            student=self.student_a, examination=self.exam, subject=self.maths, class_room=self.classroom,
            class_score=Decimal("35"), exam_score=Decimal("50"), user=self.user,
        )
        self.assertEqual(result.total_score, Decimal("85"))
        self.assertEqual(result.grade, "A1")
        self.assertEqual(result.remark, "Excellent")

    def test_save_result_rejects_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            save_result(
                student=self.student_a, examination=self.exam, subject=self.maths, class_room=self.classroom,
                class_score=Decimal("50"), exam_score=Decimal("50"), user=self.user,
            )

    def test_student_term_results(self) -> None:
        save_result(student=self.student_a, examination=self.exam, subject=self.maths, class_room=self.classroom, class_score=Decimal("40"), exam_score=Decimal("60"), user=self.user)
        save_result(student=self.student_a, examination=self.exam, subject=self.english, class_room=self.classroom, class_score=Decimal("20"), exam_score=Decimal("20"), user=self.user)
        rows, average = student_term_results(self.student_a, self.term)
        self.assertEqual(len(rows), 2)
        self.assertEqual(average, 70.0)

    def test_class_rankings(self) -> None:
        save_result(student=self.student_a, examination=self.exam, subject=self.maths, class_room=self.classroom, class_score=Decimal("40"), exam_score=Decimal("60"), user=self.user)
        save_result(student=self.student_b, examination=self.exam, subject=self.maths, class_room=self.classroom, class_score=Decimal("10"), exam_score=Decimal("10"), user=self.user)
        rankings = class_rankings(self.classroom, self.exam)
        self.assertEqual(rankings[0]["student_id"], self.student_a.pk)
        self.assertEqual(rankings[0]["position"], 1)


class ResultViewTests(TestCase):
    """Verify result pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.term = Term.objects.create(academic_year=cls.year, name="Term 1", start_date="2025-09-01", end_date="2025-12-19", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.maths = Subject.objects.create(name="Mathematics", code="MATH", is_core=True)
        cls.exam = Examination.objects.create(
            name="End of Term 1 Examination", exam_type=Examination.Type.EXAMINATION,
            academic_year=cls.year, term=cls.term, start_date="2025-12-08", end_date="2025-12-12",
        )
        cls.student = Student.objects.create(admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01")
        StudentEnrollment.objects.create(student=cls.student, academic_year=cls.year, class_room=cls.classroom)
        cls.classroom.subjects.add(cls.maths)
        cls.scheme = GradeScheme.objects.create(name="Test Scheme", is_active=True)
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("80"), max_score=Decimal("100"), grade="A1", remark="Excellent")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("70"), max_score=Decimal("80"), grade="B2", remark="Very Good")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("60"), max_score=Decimal("70"), grade="C4", remark="Good")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("50"), max_score=Decimal("60"), grade="D7", remark="Credit")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("40"), max_score=Decimal("50"), grade="E8", remark="Pass")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("0"), max_score=Decimal("40"), grade="F9", remark="Fail")

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_examination_list(self) -> None:
        response = self.client.get(reverse("results:examination_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "End of Term 1")

    def test_examination_list_shows_delete_button(self) -> None:
        response = self.client.get(reverse("results:examination_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, reverse("results:examination_delete", args=[self.exam.pk])
        )

    def test_examination_delete(self) -> None:
        url = reverse("results:examination_delete", args=[self.exam.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(url)
        self.assertRedirects(response, reverse("results:examination_list"))
        self.assertFalse(Examination.objects.filter(pk=self.exam.pk).exists())

    def test_result_list(self) -> None:
        response = self.client.get(reverse("results:list"))
        self.assertEqual(response.status_code, 200)

    def test_record_results_post(self) -> None:
        url = reverse("results:record")
        response = self.client.post(
            url,
            {
                "class": self.classroom.pk,
                "term": self.term.pk,
                f"student_{self.student.pk}_subject_{self.maths.pk}_class_score": "35",
                f"student_{self.student.pk}_subject_{self.maths.pk}_exam_score": "50",
            },
        )
        self.assertRedirects(response, f"{url}?class={self.classroom.pk}&term={self.term.pk}")
        self.assertTrue(StudentResult.objects.filter(student=self.student, subject=self.maths).exists())
        self.assertEqual(StudentResult.objects.first().grade, "A1")

    def test_class_sheet(self) -> None:
        response = self.client.get(reverse("results:class_sheet", args=[self.exam.pk, self.classroom.pk]))
        self.assertEqual(response.status_code, 200)

    def test_student_report(self) -> None:
        response = self.client.get(reverse("results:student_report", args=[self.student.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama Serwaa")

    def test_student_report_shows_school_header_grade_and_remarks(self) -> None:
        save_result(
            student=self.student, examination=self.exam, subject=self.maths, class_room=self.classroom,
            class_score=Decimal("35"), exam_score=Decimal("50"), user=self.user,
        )
        response = self.client.get(reverse("results:student_report", args=[self.student.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ebenezer Educational Centre")
        self.assertContains(response, "A1")
        self.assertContains(response, "teacherRemark")
        self.assertContains(response, "principalRemark")
        self.assertContains(response, "Overall Average")

    def test_results_export(self) -> None:
        response = self.client.get(reverse("results:export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
