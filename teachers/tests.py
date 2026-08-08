"""Tests for the teachers application."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Subject

from .models import DutyAssignment, DutyType, Teacher, TeacherClassAssignment, TeacherSubjectAssignment
from .services import assign_class, assign_subject, generate_employee_number

User = get_user_model()


class TeacherServicesTests(TestCase):
    """Verify teacher number generation and assignments."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.subject = Subject.objects.create(name="Mathematics", code="MATH", is_core=True)

    def test_generate_employee_number(self) -> None:
        number = generate_employee_number()
        self.assertRegex(number, r"^TCH-\d{4}-\d{4}$")

    def test_generate_employee_number_respects_config(self) -> None:
        from settings_app.models import EmployeeNumberConfig

        config = EmployeeNumberConfig.get()
        config.prefix = "STAFF"
        config.include_year = False
        config.starting_number = 10
        config.digit_padding = 3
        config.save()

        number = generate_employee_number()
        self.assertEqual(number, "STAFF-010")

    def test_assign_class_single_teacher_per_class(self) -> None:
        teacher = Teacher.objects.create(employee_number=generate_employee_number(), first_name="Kofi", last_name="Annor")
        assign_class(teacher, self.classroom, self.year, is_form_teacher=True)
        self.assertEqual(TeacherClassAssignment.objects.count(), 1)
        teacher.refresh_from_db()
        self.assertTrue(teacher.is_form_teacher)

    def test_assign_class_allows_multiple_teachers(self) -> None:
        first = Teacher.objects.create(employee_number=generate_employee_number(), first_name="Kofi", last_name="Annor")
        second = Teacher.objects.create(employee_number=generate_employee_number(), first_name="Ama", last_name="Boateng")
        assign_class(first, self.classroom, self.year)
        assign_class(second, self.classroom, self.year)
        self.assertEqual(TeacherClassAssignment.objects.filter(class_room=self.classroom, academic_year=self.year).count(), 2)

    def test_assign_class_prevents_same_teacher_twice(self) -> None:
        teacher = Teacher.objects.create(employee_number=generate_employee_number(), first_name="Kofi", last_name="Annor")
        assign_class(teacher, self.classroom, self.year)
        with self.assertRaises(ValidationError):
            assign_class(teacher, self.classroom, self.year)

    def test_assign_class_one_form_teacher_per_class(self) -> None:
        first = Teacher.objects.create(employee_number=generate_employee_number(), first_name="Kofi", last_name="Annor")
        second = Teacher.objects.create(employee_number=generate_employee_number(), first_name="Ama", last_name="Boateng")
        assign_class(first, self.classroom, self.year, is_form_teacher=True)
        assign_class(second, self.classroom, self.year, is_form_teacher=True)
        self.assertEqual(
            TeacherClassAssignment.objects.filter(class_room=self.classroom, academic_year=self.year, is_form_teacher=True).count(),
            1,
        )

    def test_assign_subject(self) -> None:
        teacher = Teacher.objects.create(employee_number=generate_employee_number(), first_name="Ama", last_name="Boateng")
        assign_subject(teacher, self.subject, self.year)
        self.assertEqual(TeacherSubjectAssignment.objects.count(), 1)


class TeacherViewTests(TestCase):
    """Verify teacher pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.teacher = Teacher.objects.create(
            employee_number="TCH-2025-0001",
            first_name="Kofi",
            last_name="Annor",
            gender="M",
        )

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_teacher_list(self) -> None:
        response = self.client.get(reverse("teachers:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Annor")

    def test_teacher_detail(self) -> None:
        response = self.client.get(reverse("teachers:detail", args=[self.teacher.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kofi Annor")

    def test_teacher_create(self) -> None:
        response = self.client.post(
            reverse("teachers:add"),
            {
                "employee_number": "TCH-2025-0002",
                "first_name": "Ama",
                "last_name": "Boateng",
                "gender": "F",
            },
        )
        self.assertRedirects(response, reverse("teachers:list"))
        self.assertTrue(Teacher.objects.filter(first_name="Ama").exists())

    def test_teacher_export(self) -> None:
        response = self.client.get(reverse("teachers:export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])


class TeacherWorkspaceTests(TestCase):
    """Verify the teacher workspace is correctly gated."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.admin = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.normal = User.objects.create_user(username="normal", password="StrongPass123!")
        cls.teacher_user = User.objects.create_user(username="tch", password="StrongPass123!")
        cls.granted_user = User.objects.create_user(username="granted", password="StrongPass123!")
        cls.granted_user.user_permissions.add(
            Permission.objects.get(
                codename="view_teacher_workspace", content_type__app_label="teacher_workspace"
            )
        )
        Teacher.objects.create(
            user=cls.teacher_user,
            employee_number="TCH-2025-0001",
            first_name="Kofi",
            last_name="Annor",
        )

    def test_dashboard_requires_login(self) -> None:
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_blocks_non_teacher(self) -> None:
        self.client.force_login(self.normal)
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 403)

    def test_dashboard_allows_teacher_profile(self) -> None:
        self.client.force_login(self.teacher_user)
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 200)

    def test_dashboard_allows_admin(self) -> None:
        self.client.force_login(self.admin)
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 200)

    def test_dashboard_allows_user_with_permission(self) -> None:
        self.client.force_login(self.granted_user)
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "You do not have a teacher profile linked")
        self.assertContains(response, "school-wide overview")

    def test_class_roster_allows_user_with_permission(self) -> None:
        from academics.models import AcademicYear, SchoolLevel

        level = SchoolLevel.objects.create(name="Primary", code="PRI")
        classroom = ClassRoom.objects.create(level=level, name="Primary 4", code="P4")
        self.client.force_login(self.granted_user)
        response = self.client.get(reverse("teacher_workspace:class_roster", args=[classroom.pk]))
        self.assertEqual(response.status_code, 200)

    def test_dashboard_displays_teacher_information(self) -> None:
        from academics.models import AcademicYear, SchoolLevel, Subject
        from students.models import Student, StudentEnrollment
        from .services import assign_class, assign_subject

        year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-08-31", is_current=True)
        level = SchoolLevel.objects.create(name="Primary", code="PRI")
        classroom = ClassRoom.objects.create(level=level, name="Primary 4", code="P4")
        subject = Subject.objects.create(name="Mathematics", code="MATH", is_core=True)
        teacher = Teacher.objects.get(user=self.teacher_user)
        assign_class(teacher, classroom, year, is_form_teacher=True)
        assign_subject(teacher, subject, year)
        student = Student.objects.create(admission_number="EBS-2026-0001", first_name="Ama", last_name="Boateng", gender="F", date_of_birth="2015-04-10")
        StudentEnrollment.objects.create(student=student, academic_year=year, class_room=classroom, is_current=True)

        self.client.force_login(self.teacher_user)
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kofi Annor")
        self.assertContains(response, "Primary 4")
        self.assertContains(response, "Mathematics")
        self.assertContains(response, "Ama Boateng")
        self.assertContains(response, "Form Teacher")
        self.assertNotContains(response, "You do not have a teacher profile")

    def test_dashboard_superuser_sees_teacher_list(self) -> None:
        self.client.force_login(self.admin)
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "You do not have a teacher profile")
        self.assertNotContains(response, "school-wide overview")
        self.assertContains(response, "Kofi Annor")
        self.assertContains(response, "View Workspace")

    def test_dashboard_superuser_opens_teacher_workspace(self) -> None:
        from academics.models import AcademicYear, SchoolLevel, Subject
        from students.models import Student, StudentEnrollment
        from .services import assign_class, assign_subject

        year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-08-31", is_current=True)
        level = SchoolLevel.objects.create(name="Primary", code="PRI")
        classroom = ClassRoom.objects.create(level=level, name="Primary 4", code="P4")
        subject = Subject.objects.create(name="Mathematics", code="MATH", is_core=True)
        teacher = Teacher.objects.get(user=self.teacher_user)
        assign_class(teacher, classroom, year, is_form_teacher=True)
        assign_subject(teacher, subject, year)
        student = Student.objects.create(admission_number="EBS-2026-0001", first_name="Ama", last_name="Boateng", gender="F", date_of_birth="2015-04-10")
        StudentEnrollment.objects.create(student=student, academic_year=year, class_room=classroom, is_current=True)

        self.client.force_login(self.admin)
        response = self.client.get(reverse("teacher_workspace:teacher_detail", args=[teacher.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kofi Annor")
        self.assertContains(response, "Primary 4")
        self.assertContains(response, "Mathematics")
        self.assertContains(response, "Ama Boateng")
        self.assertContains(response, "Form Teacher")
        self.assertNotContains(response, "You do not have a teacher profile")

    def test_teacher_detail_blocks_non_superuser(self) -> None:
        teacher = Teacher.objects.get(user=self.teacher_user)
        self.client.force_login(self.granted_user)
        response = self.client.get(reverse("teacher_workspace:teacher_detail", args=[teacher.pk]))
        self.assertEqual(response.status_code, 403)
        self.client.logout()
        self.client.force_login(self.teacher_user)
        response = self.client.get(reverse("teacher_workspace:teacher_detail", args=[teacher.pk]))
        self.assertEqual(response.status_code, 403)

    def test_dashboard_overview_shows_warning_for_permission_user(self) -> None:
        self.client.force_login(self.granted_user)
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "school-wide overview")
        self.assertContains(response, "All Classes")


class DutyRosterTests(TestCase):
    """Verify the duty roster timetable and its management actions."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.normal = User.objects.create_user(username="normal", password="StrongPass123!")
        cls.teacher = Teacher.objects.create(
            employee_number="TCH-2025-0001",
            first_name="Kofi",
            last_name="Annor",
            gender="M",
        )
        cls.duty_type = DutyType.objects.create(name="Break Duty", description="Supervise the break yard")
        cls.assignment = DutyAssignment.objects.create(
            teacher=cls.teacher,
            day=DutyAssignment.Day.MONDAY,
            duty_type=cls.duty_type,
        )

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_roster_requires_permission(self) -> None:
        self.client.logout()
        self.client.force_login(self.normal)
        response = self.client.get(reverse("teachers:duty_roster"))
        self.assertEqual(response.status_code, 403)

    def test_roster_displays_teacher_and_duties(self) -> None:
        response = self.client.get(reverse("teachers:duty_roster"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kofi Annor")
        self.assertContains(response, "Break Duty")
        self.assertContains(response, "Monday")
        self.assertContains(response, "Add Duties")

    def test_duty_add_assigns_duty(self) -> None:
        other = DutyType.objects.create(name="Morning Assembly")
        response = self.client.post(
            reverse("teachers:duty_add"),
            {"teacher": self.teacher.pk, "day": "TUE", "duty_type": other.pk},
        )
        self.assertRedirects(response, reverse("teachers:duty_roster"))
        self.assertTrue(
            DutyAssignment.objects.filter(teacher=self.teacher, day="TUE", duty_type=other).exists()
        )

    def test_duty_add_blocks_duplicate(self) -> None:
        response = self.client.post(
            reverse("teachers:duty_add"),
            {"teacher": self.teacher.pk, "day": "MON", "duty_type": self.duty_type.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already has this duty assigned on that day")

    def test_duty_add_requires_permission(self) -> None:
        self.client.logout()
        self.client.force_login(self.normal)
        response = self.client.post(
            reverse("teachers:duty_add"),
            {"teacher": self.teacher.pk, "day": "TUE", "duty_type": self.duty_type.pk},
        )
        self.assertEqual(response.status_code, 403)

    def test_duty_type_add_creates_duty(self) -> None:
        response = self.client.post(
            reverse("teachers:duty_type_add"),
            {"name": "Lunch Duty", "description": "Oversee the dining hall"},
        )
        self.assertRedirects(response, reverse("teachers:duty_roster"))
        self.assertTrue(DutyType.objects.filter(name="Lunch Duty").exists())

    def test_duty_type_add_blocks_duplicate_name(self) -> None:
        response = self.client.post(
            reverse("teachers:duty_type_add"),
            {"name": "Break Duty"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")

    def test_duty_delete_archives_assignment(self) -> None:
        response = self.client.post(reverse("teachers:duty_delete", args=[self.assignment.pk]))
        self.assertRedirects(response, reverse("teachers:duty_roster"))
        self.assignment.refresh_from_db()
        self.assertFalse(self.assignment.is_active)
