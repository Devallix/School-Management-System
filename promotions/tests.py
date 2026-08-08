"""Tests for the promotions application."""

from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term
from results.models import Examination
from results.services import save_result
from settings_app.models import AcademicConfiguration, GradeBand, GradeScheme
from students.models import Student, StudentEnrollment

from .models import PromotionBatch, PromotionRecord
from .services import promotion_candidates, promotion_threshold, run_promotion

User = get_user_model()


class PromotionServicesTests(TestCase):
    """Verify the promotion workflow."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year1 = AcademicYear.objects.create(name="2024/2025", start_date="2024-09-01", end_date="2025-07-31")
        cls.year2 = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.term1 = Term.objects.create(academic_year=cls.year1, name="Term 1", start_date="2024-09-01", end_date="2024-12-19")
        cls.primary = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.jhs = SchoolLevel.objects.create(name="Junior High School", code="JHS", next_level=None)
        cls.primary.next_level = cls.jhs
        cls.primary.save()
        cls.p6 = ClassRoom.objects.create(level=cls.primary, name="Primary 6", code="P6")
        cls.jhs1 = ClassRoom.objects.create(level=cls.jhs, name="JHS 1", code="JHS1")
        cls.maths = Subject.objects.create(name="Mathematics", code="MATH", is_core=True)
        cls.scheme = GradeScheme.objects.create(name="Test Scheme", is_active=True)
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("80"), max_score=Decimal("100"), grade="A1", remark="Excellent")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("0"), max_score=Decimal("40"), grade="F9", remark="Fail")
        cls.exam = Examination.objects.create(
            name="End of Term", exam_type=Examination.Type.EXAMINATION,
            academic_year=cls.year1, term=cls.term1, start_date="2024-12-08", end_date="2024-12-12",
        )
        cls.good = Student.objects.create(admission_number="EBS-2024-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2012-01-01")
        cls.weak = Student.objects.create(admission_number="EBS-2024-0002", first_name="Kwesi", last_name="Osei", gender="M", date_of_birth="2012-02-02")
        StudentEnrollment.objects.create(student=cls.good, academic_year=cls.year1, class_room=cls.p6)
        StudentEnrollment.objects.create(student=cls.weak, academic_year=cls.year1, class_room=cls.p6)
        save_result(student=cls.good, examination=cls.exam, subject=cls.maths, class_room=cls.p6, class_score=Decimal("40"), exam_score=Decimal("60"), user=cls.user)
        save_result(student=cls.weak, examination=cls.exam, subject=cls.maths, class_room=cls.p6, class_score=Decimal("10"), exam_score=Decimal("5"), user=cls.user)

    def test_candidates_recommendation(self) -> None:
        candidates = promotion_candidates(self.p6, self.year1)
        by_id = {c["student"].pk: c for c in candidates}
        self.assertEqual(by_id[self.good.pk]["recommended"], "PROMOTED")
        self.assertEqual(by_id[self.weak.pk]["recommended"], "DEMOTED")
        self.assertEqual(by_id[self.good.pk]["grade"], "A1")
        self.assertEqual(by_id[self.weak.pk]["grade"], "F9")

    def test_run_promotion_moves_enrollment(self) -> None:
        batch = run_promotion(from_class=self.p6, from_year=self.year1, to_year=self.year2, user=self.user)
        self.assertEqual(PromotionBatch.objects.count(), 1)
        self.assertEqual(batch.status, PromotionBatch.Status.COMPLETED)
        records = batch.records.all()
        self.assertEqual(records.count(), 2)
        promoted = records.get(student=self.good)
        self.assertEqual(promoted.status, PromotionRecord.Status.PROMOTED)
        self.assertEqual(promoted.to_class, self.jhs1)
        enrollment = self.good.enrollments.get(academic_year=self.year2, is_current=True)
        self.assertEqual(enrollment.class_room, self.jhs1)

    def test_run_promotion_repeat_stays_in_class(self) -> None:
        batch = run_promotion(from_class=self.p6, from_year=self.year1, to_year=self.year2, user=self.user)
        repeated = batch.records.get(student=self.weak)
        self.assertEqual(repeated.status, PromotionRecord.Status.REPEATED)
        enrollment = self.weak.enrollments.get(academic_year=self.year2, is_current=True)
        self.assertEqual(enrollment.class_room, self.p6)

    def test_promotion_threshold_reads_from_config(self) -> None:
        config = AcademicConfiguration.get()
        candidates = promotion_candidates(self.p6, self.year1)
        by_id = {c["student"].pk: c for c in candidates}
        self.assertEqual(by_id[self.weak.pk]["recommended"], "DEMOTED")
        config.promotion_threshold = 10
        config.save()
        candidates = promotion_candidates(self.p6, self.year1)
        by_id = {c["student"].pk: c for c in candidates}
        self.assertEqual(by_id[self.weak.pk]["recommended"], "PROMOTED")
        self.assertEqual(by_id[self.good.pk]["recommended"], "PROMOTED")


class PromotionGraduationTests(TestCase):
    """Verify students in the final level graduate."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year1 = AcademicYear.objects.create(name="2024/2025", start_date="2024-09-01", end_date="2025-07-31")
        cls.year2 = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.jhs = SchoolLevel.objects.create(name="Junior High School", code="JHS")
        cls.jhs3 = ClassRoom.objects.create(level=cls.jhs, name="JHS 3", code="JHS3")
        cls.student = Student.objects.create(admission_number="EBS-2024-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2010-01-01")
        StudentEnrollment.objects.create(student=cls.student, academic_year=cls.year1, class_room=cls.jhs3)

    def test_graduate_when_no_next_level(self) -> None:
        batch = run_promotion(from_class=self.jhs3, from_year=self.year1, to_year=self.year2, user=self.user)
        record = batch.records.get(student=self.student)
        self.assertEqual(record.status, PromotionRecord.Status.GRADUATED)
        self.assertIsNone(record.to_class)
        self.assertFalse(self.student.enrollments.filter(academic_year=self.year2).exists())


class PromotionViewTests(TestCase):
    """Verify promotion pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year1 = AcademicYear.objects.create(name="2024/2025", start_date="2024-09-01", end_date="2025-07-31")
        cls.year2 = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.next_level = SchoolLevel.objects.create(name="Junior High School", code="JHS")
        cls.level.next_level = cls.next_level
        cls.level.save()
        cls.p6 = ClassRoom.objects.create(level=cls.level, name="Primary 6", code="P6")
        cls.jhs1 = ClassRoom.objects.create(level=cls.next_level, name="JHS 1", code="J1")
        cls.term = Term.objects.create(academic_year=cls.year1, name="Term 1", start_date="2024-09-01", end_date="2024-12-19")
        cls.exam = Examination.objects.create(
            name="End of Term", exam_type=Examination.Type.EXAMINATION,
            academic_year=cls.year1, term=cls.term, start_date="2024-12-08", end_date="2024-12-12",
        )
        cls.subject = Subject.objects.create(name="Mathematics", code="MATH", is_core=True)
        cls.student = Student.objects.create(admission_number="EBS-2024-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2012-01-01")
        cls.weak = Student.objects.create(admission_number="EBS-2024-0002", first_name="Kwesi", last_name="Osei", gender="M", date_of_birth="2012-02-02")
        StudentEnrollment.objects.create(student=cls.student, academic_year=cls.year1, class_room=cls.p6)
        StudentEnrollment.objects.create(student=cls.weak, academic_year=cls.year1, class_room=cls.p6)
        save_result(student=cls.student, examination=cls.exam, subject=cls.subject, class_room=cls.p6, class_score=Decimal("40"), exam_score=Decimal("60"), user=cls.user)
        save_result(student=cls.weak, examination=cls.exam, subject=cls.subject, class_room=cls.p6, class_score=Decimal("10"), exam_score=Decimal("5"), user=cls.user)

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_promotion_list(self) -> None:
        response = self.client.get(reverse("promotions:list"))
        self.assertEqual(response.status_code, 200)

    def test_promotion_overview_load(self) -> None:
        response = self.client.get(
            reverse("promotions:list"),
            {"class_room": self.p6.pk, "academic_year": self.year1.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama")
        self.assertContains(response, "Serwaa")
        self.assertContains(response, "Kwesi")
        self.assertContains(response, "Osei")
        self.assertContains(response, "Promoted")
        self.assertContains(response, "Demoted")

    def test_promotion_list_paginated(self) -> None:
        for index in range(26):
            student = Student.objects.create(
                admission_number=f"EBS-2024-{index + 100:04d}",
                first_name=f"Student{index}",
                last_name="Test",
                gender="M",
                date_of_birth="2012-03-03",
            )
            StudentEnrollment.objects.create(student=student, academic_year=self.year1, class_room=self.p6)
            save_result(
                student=student, examination=self.exam, subject=self.subject, class_room=self.p6,
                class_score=Decimal("40"), exam_score=Decimal("60"), user=self.user,
            )
        url = reverse("promotions:list")
        response = self.client.get(url, {"class_room": self.p6.pk, "academic_year": self.year1.pk})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["candidates"]), 25)
        self.assertTrue(response.context["page_obj"].has_other_pages)
        response = self.client.get(url, {"class_room": self.p6.pk, "academic_year": self.year1.pk, "page": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["candidates"]), 3)

    def test_promotion_export_promoted_only(self) -> None:
        response = self.client.get(
            reverse("promotions:list"),
            {"class_room": self.p6.pk, "academic_year": self.year1.pk, "export": "xlsx", "status": "promoted"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertIn("promotions-Primary 6-2024/2025-promoted.xlsx", response["Content-Disposition"])
        ws = load_workbook(BytesIO(response.content)).active
        first_names = [row[0] for row in ws.iter_rows(min_row=2, values_only=True)]
        self.assertEqual(first_names, ["Ama"])
        second_names = [row[1] for row in ws.iter_rows(min_row=2, values_only=True)]
        self.assertEqual(second_names, ["Serwaa"])
        self.assertEqual(ws.cell(row=2, column=5).value, "JHS 1")
        self.assertEqual(ws.cell(row=2, column=8).value, "JHS 1")

    def test_promotion_export_demoted_only(self) -> None:
        response = self.client.get(
            reverse("promotions:list"),
            {"class_room": self.p6.pk, "academic_year": self.year1.pk, "export": "xlsx", "status": "demoted"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("promotions-Primary 6-2024/2025-demoted.xlsx", response["Content-Disposition"])
        ws = load_workbook(BytesIO(response.content)).active
        first_names = [row[0] for row in ws.iter_rows(min_row=2, values_only=True)]
        self.assertEqual(first_names, ["Kwesi"])
        second_names = [row[1] for row in ws.iter_rows(min_row=2, values_only=True)]
        self.assertEqual(second_names, ["Osei"])
        self.assertEqual(ws.cell(row=2, column=5).value, "Primary 6")
        self.assertIsNone(ws.cell(row=2, column=8).value)

    def test_promotion_export_requires_status(self) -> None:
        response = self.client.get(
            reverse("promotions:list"),
            {"class_room": self.p6.pk, "academic_year": self.year1.pk, "export": "xlsx"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    def test_promotion_export_capitalizes_names(self) -> None:
        student = Student.objects.create(
            admission_number="EBS-2024-0003", first_name="efua", last_name="asante",
            gender="F", date_of_birth="2012-03-03",
        )
        StudentEnrollment.objects.create(student=student, academic_year=self.year1, class_room=self.p6)
        save_result(
            student=student, examination=self.exam, subject=self.subject, class_room=self.p6,
            class_score=Decimal("40"), exam_score=Decimal("60"), user=self.user,
        )
        response = self.client.get(
            reverse("promotions:list"),
            {"class_room": self.p6.pk, "academic_year": self.year1.pk, "export": "xlsx", "status": "promoted"},
        )
        ws = load_workbook(BytesIO(response.content)).active
        first_names = [row[0] for row in ws.iter_rows(min_row=2, values_only=True)]
        self.assertIn("Efua", first_names)
        last_names = [row[1] for row in ws.iter_rows(min_row=2, values_only=True)]
        self.assertIn("Asante", last_names)
