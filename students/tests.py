"""Tests for the students application."""

import io

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Term

from .models import AdmissionApplication, Guardian, Student, StudentEnrollment
from .services import enroll_student, import_students_from_excel, register_student_from_application

User = get_user_model()


class StudentServicesTests(TestCase):
    """Verify admission/registration/enrollment workflows."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.term = Term.objects.create(
            academic_year=cls.year, name="First Term", start_date="2025-09-01", end_date="2025-12-19", is_current=True
        )
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")

    def test_admission_number_sequence(self) -> None:
        n1 = enroll_student_helper(self)
        self.assertRegex(Student.objects.get(pk=n1).admission_number, r"^EBS-\d{4}-\d{4}$")

    def test_register_student_from_application(self) -> None:
        app = AdmissionApplication.objects.create(
            first_name="Kojo",
            last_name="Mensah",
            gender="M",
            date_of_birth="2014-05-01",
            phone_number="0241111111",
            requested_class=self.classroom,
            status=AdmissionApplication.Status.APPROVED,
        )
        student = register_student_from_application(app, self.user)
        self.assertEqual(student.first_name, "Kojo")
        self.assertEqual(app.status, AdmissionApplication.Status.COMPLETED)
        self.assertTrue(student.enrollments.filter(class_room=self.classroom, is_current=True).exists())

    def test_enroll_student_requires_year(self) -> None:
        student = enroll_student_helper(self)
        other_year = AcademicYear.objects.create(name="2026/2027", start_date="2026-09-01", end_date="2027-07-31")
        enroll_student(Student.objects.get(pk=student), self.classroom, other_year)
        student_obj = Student.objects.get(pk=student)
        self.assertEqual(student_obj.enrollments.filter(is_current=True).count(), 1)
        self.assertEqual(student_obj.get_current_enrollment().academic_year, other_year)

    def test_import_students_from_excel(self) -> None:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(["First Name", "Last Name", "Gender", "Date of Birth"])
        ws.append(["Ama", "Serwaa", "Female", "2014-03-05"])
        ws.append(["Kwesi", "Osei", "Male", "13/02/2013"])
        ws.append(["Bad", "Row", "", "not-a-date"])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        imported, errors = import_students_from_excel(buffer)
        self.assertEqual(imported, 2)
        self.assertEqual(len(errors), 1)
        self.assertIn("Row 4", errors[0])
        self.assertTrue(Student.objects.filter(first_name="Ama", last_name="Serwaa").exists())
        self.assertTrue(Student.objects.filter(first_name="Kwesi", last_name="Osei").exists())

    def test_import_students_from_excel_enrolls_into_class(self) -> None:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(["First Name", "Last Name", "Gender", "Date of Birth", "Admission Number"])
        ws.append(["Akosua", "Owusu", "Female", "2014-03-05", "EBS-2025-0100"])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        imported, errors = import_students_from_excel(buffer, self.classroom, self.year)
        self.assertEqual(imported, 1)
        self.assertEqual(errors, [])
        student = Student.objects.get(first_name="Akosua")
        self.assertTrue(
            StudentEnrollment.objects.filter(
                student=student, class_room=self.classroom, academic_year=self.year, is_current=True
            ).exists()
        )

    def test_import_students_from_excel_enrolls_into_class_with_term(self) -> None:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(["First Name", "Last Name", "Gender", "Date of Birth", "Admission Number"])
        ws.append(["Efua", "Tetteh", "Female", "2014-06-01", "EBS-2025-0101"])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        imported, errors = import_students_from_excel(buffer, self.classroom, self.year, self.term)
        self.assertEqual(imported, 1)
        self.assertEqual(errors, [])
        student = Student.objects.get(first_name="Efua")
        enrollment = StudentEnrollment.objects.get(student=student)
        self.assertEqual(enrollment.term, self.term)
        self.assertEqual(enrollment.class_room, self.classroom)

    def test_import_students_from_excel_reuses_existing_admission(self) -> None:
        from openpyxl import Workbook

        existing = Student.objects.create(
            admission_number="EBS-2025-0002",
            first_name="Ama",
            last_name="Serwaa",
            gender="F",
            date_of_birth="2013-01-01",
        )
        wb = Workbook()
        ws = wb.active
        ws.append(["First Name", "Last Name", "Gender", "Date of Birth", "Admission Number"])
        ws.append(["Ama", "Serwaa", "Female", "2013-01-01", existing.admission_number])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        imported, errors = import_students_from_excel(buffer, self.classroom, self.year)
        self.assertEqual(imported, 1)
        self.assertEqual(errors, [])
        self.assertEqual(Student.objects.filter(admission_number=existing.admission_number).count(), 1)
        self.assertTrue(existing.enrollments.filter(class_room=self.classroom, academic_year=self.year).exists())

    def test_student_names_title_cased_on_save(self) -> None:
        student = Student.objects.create(
            admission_number="EBS-2025-0099",
            first_name="  ama ",
            last_name="serwaa",
            other_names="ofosu",
            gender="F",
            date_of_birth="2013-01-01",
        )
        self.assertEqual(student.first_name, "Ama")
        self.assertEqual(student.last_name, "Serwaa")
        self.assertEqual(student.other_names, "Ofosu")


def enroll_student_helper(testcase) -> int:
    student = Student.objects.create(
        admission_number="EBS-2025-0001",
        first_name="Ama",
        last_name="Serwaa",
        gender="F",
        date_of_birth="2013-01-01",
    )
    enroll_student(student, testcase.classroom, testcase.year)
    return student.pk


class StudentViewTests(TestCase):
    """Verify student pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.term = Term.objects.create(
            academic_year=cls.year, name="First Term", start_date="2025-09-01", end_date="2025-12-19", is_current=True
        )
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.student = Student.objects.create(
            admission_number="EBS-2025-0001",
            first_name="Ama",
            last_name="Serwaa",
            gender="F",
            date_of_birth="2013-01-01",
        )

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_student_list(self) -> None:
        response = self.client.get(reverse("students:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Serwaa")

    def test_student_list_live_search_filters_matches(self) -> None:
        Student.objects.create(
            admission_number="EBS-2025-0003",
            first_name="Kwesi",
            last_name="Osei",
            gender="M",
            date_of_birth="2013-03-03",
        )
        response = self.client.get(
            reverse("students:list") + "?q=ama",
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("Ama", data["tbody"])
        self.assertNotIn("Kwesi", data["tbody"])

    def test_student_list_live_search_empty_returns_all(self) -> None:
        response = self.client.get(
            reverse("students:list"),
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("Serwaa", data["tbody"])

    def test_student_list_live_search_no_match_shows_empty_state(self) -> None:
        response = self.client.get(
            reverse("students:list") + "?q=zzz",
            headers={"X-Requested-With": "XMLHttpRequest"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("No students match your search", data["tbody"])

    def test_student_detail(self) -> None:
        response = self.client.get(reverse("students:detail", args=[self.student.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama Serwaa")

    def test_student_create(self) -> None:
        response = self.client.post(
            reverse("students:add"),
            {
                "admission_number": "EBS-2025-0002",
                "first_name": "Kwesi",
                "last_name": "Osei",
                "gender": "M",
                "date_of_birth": "2013-02-02",
            },
        )
        self.assertRedirects(response, reverse("students:list"))
        self.assertTrue(Student.objects.filter(first_name="Kwesi").exists())

    def test_student_export(self) -> None:
        response = self.client.get(reverse("students:export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])

    def test_guardian_create(self) -> None:
        response = self.client.post(
            reverse("students:guardian_add"),
            {"first_name": "Yaa", "last_name": "Serwaa", "phone_number": "0242222222"},
        )
        self.assertRedirects(response, reverse("students:guardian_list"))
        self.assertTrue(Guardian.objects.filter(first_name="Yaa").exists())

    def test_admission_approve_then_register(self) -> None:
        app = AdmissionApplication.objects.create(
            first_name="Kojo", last_name="Mensah", gender="M",
            date_of_birth="2014-05-01", phone_number="0241111111",
            requested_class=self.classroom,
        )
        response = self.client.get(reverse("students:admission_status", args=[app.pk, "APPROVED"]))
        self.assertRedirects(response, reverse("students:admission_detail", args=[app.pk]))
        app.refresh_from_db()
        self.assertEqual(app.status, AdmissionApplication.Status.APPROVED)
        response = self.client.get(reverse("students:admission_register", args=[app.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Student.objects.filter(first_name="Kojo").exists())

    def test_student_enrollment_page_renders(self) -> None:
        response = self.client.get(reverse("students:enrollment"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Students Enrollment")
        self.assertContains(response, "Import &amp; Enroll")

    def test_student_enrollment_shows_roster(self) -> None:
        enroll_student(self.student, self.classroom, self.year)
        url = f"{reverse('students:enrollment')}?class_room={self.classroom.pk}&academic_year={self.year.pk}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama Serwaa")
        self.assertContains(response, self.student.admission_number)

    def test_student_enrollment_roster_paginated(self) -> None:
        students = Student.objects.bulk_create(
            Student(
                admission_number=f"EBS-2025-{index + 4000:04d}",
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
        url = f"{reverse('students:enrollment')}?class_room={self.classroom.pk}&academic_year={self.year.pk}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["enrollments"]), 25)
        self.assertTrue(response.context["page_obj"].has_other_pages)
        response = self.client.get(f"{url}&page=2")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["enrollments"]), 1)

    def test_student_enrollment_import(self) -> None:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(["First Name", "Last Name", "Gender", "Date of Birth", "Admission Number"])
        ws.append(["Akosua", "Owusu", "Female", "2014-03-05", "EBS-2025-0200"])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        buffer.name = "students.xlsx"

        response = self.client.post(
            reverse("students:enrollment"),
            {
                "class_room": self.classroom.pk,
                "academic_year": self.year.pk,
                "term": self.term.pk,
                "file": buffer,
            },
        )
        self.assertRedirects(
            response,
            f"{reverse('students:enrollment')}?class_room={self.classroom.pk}&academic_year={self.year.pk}&term={self.term.pk}",
        )
        student = Student.objects.get(first_name="Akosua")
        enrollment = StudentEnrollment.objects.get(student=student)
        self.assertEqual(enrollment.term, self.term)
        self.assertEqual(enrollment.class_room, self.classroom)
        self.assertEqual(enrollment.academic_year, self.year)
        self.assertTrue(enrollment.is_current)

    def test_student_enrollment_import_rejects_term_from_other_year(self) -> None:
        from openpyxl import Workbook

        other_year = AcademicYear.objects.create(name="2024/2025", start_date="2024-09-01", end_date="2025-07-31")
        other_term = Term.objects.create(
            academic_year=other_year, name="First Term", start_date="2024-09-01", end_date="2024-12-19"
        )
        wb = Workbook()
        ws = wb.active
        ws.append(["First Name", "Last Name", "Gender", "Date of Birth", "Admission Number"])
        ws.append(["Akosua", "Owusu", "Female", "2014-03-05", "EBS-2025-0201"])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        buffer.name = "students.xlsx"

        response = self.client.post(
            reverse("students:enrollment"),
            {
                "class_room": self.classroom.pk,
                "academic_year": self.year.pk,
                "term": other_term.pk,
                "file": buffer,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Select a valid choice")
        self.assertFalse(Student.objects.filter(first_name="Akosua").exists())

    def test_student_enrollment_term_options_filtered_by_year(self) -> None:
        import re

        other_year = AcademicYear.objects.create(name="2024/2025", start_date="2024-09-01", end_date="2025-07-31")
        other_term = Term.objects.create(
            academic_year=other_year, name="Other Year Term", start_date="2024-09-01", end_date="2024-12-19"
        )

        def term_select_html(response):
            match = re.search(r'<select name="term".*?</select>', response.content.decode(), re.DOTALL)
            return match.group(0) if match else ""

        response = self.client.get(reverse("students:enrollment"))
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(f'value="{self.term.pk}"', term_select_html(response))
        self.assertNotIn(f'value="{other_term.pk}"', term_select_html(response))

        url = f"{reverse('students:enrollment')}?class_room={self.classroom.pk}&academic_year={self.year.pk}"
        response = self.client.get(url)
        self.assertIn(f'value="{self.term.pk}"', term_select_html(response))
        self.assertNotIn(f'value="{other_term.pk}"', term_select_html(response))
