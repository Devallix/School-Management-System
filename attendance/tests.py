"""Tests for the attendance application."""

from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear, ClassRoom, SchoolLevel, Term
from settings_app.models import AcademicConfiguration, SchoolProfile
from students.models import Student, StudentEnrollment

from .models import AttendanceRecord
from .services import attendance_summary, mark_attendance

User = get_user_model()


class AttendanceServicesTests(TestCase):
    """Verify attendance recording and summaries."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.term = Term.objects.create(academic_year=cls.year, name="Term 1", start_date="2025-09-01", end_date="2025-12-19", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.student = Student.objects.create(
            admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01"
        )
        StudentEnrollment.objects.create(student=cls.student, academic_year=cls.year, class_room=cls.classroom)

    def test_mark_attendance_creates_record(self) -> None:
        record = mark_attendance(student=self.student, class_room=self.classroom, status=AttendanceRecord.Status.PRESENT, user=self.user)
        self.assertEqual(AttendanceRecord.objects.count(), 1)
        self.assertEqual(record.academic_year, self.year)
        self.assertEqual(record.term, self.term)

    def test_mark_attendance_updates_existing(self) -> None:
        mark_attendance(student=self.student, class_room=self.classroom, status=AttendanceRecord.Status.PRESENT, user=self.user)
        mark_attendance(student=self.student, class_room=self.classroom, status=AttendanceRecord.Status.ABSENT, user=self.user)
        self.assertEqual(AttendanceRecord.objects.count(), 1)
        self.assertEqual(AttendanceRecord.objects.first().status, AttendanceRecord.Status.ABSENT)

    def test_attendance_summary(self) -> None:
        mark_attendance(student=self.student, class_room=self.classroom, status=AttendanceRecord.Status.PRESENT, user=self.user)
        mark_attendance(student=self.student, class_room=self.classroom, status=AttendanceRecord.Status.ABSENT, user=self.user, date=date(2025, 9, 2))
        mark_attendance(student=self.student, class_room=self.classroom, status=AttendanceRecord.Status.LATE, user=self.user, date=date(2025, 9, 3))
        summary = attendance_summary(self.student, term=self.term)
        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["present"], 1)
        self.assertEqual(summary["absent"], 1)
        self.assertEqual(summary["late"], 1)
        self.assertEqual(summary["attendance_rate"], round(2 / 3 * 100, 1))

    def _configure_attendance(self, start: str, grace: int = 0) -> None:
        profile = SchoolProfile.get()
        profile.school_start_time = time.fromisoformat(start)
        profile.save()
        config = AcademicConfiguration.get()
        config.attendance_grace_minutes = grace
        config.save()

    def test_check_in_within_grace_is_present(self) -> None:
        self._configure_attendance("08:00", grace=10)
        record = mark_attendance(
            student=self.student, class_room=self.classroom,
            status=AttendanceRecord.Status.PRESENT, user=self.user,
            check_in_time=time(8, 5),
        )
        self.assertEqual(record.status, AttendanceRecord.Status.PRESENT)
        self.assertEqual(record.check_in_time, time(8, 5))

    def test_check_in_after_grace_auto_flags_late(self) -> None:
        self._configure_attendance("08:00", grace=10)
        record = mark_attendance(
            student=self.student, class_room=self.classroom,
            status=AttendanceRecord.Status.PRESENT, user=self.user,
            check_in_time=time(8, 11),
        )
        self.assertEqual(record.status, AttendanceRecord.Status.LATE)

    def test_check_in_exactly_at_grace_deadline_is_present(self) -> None:
        self._configure_attendance("08:00", grace=10)
        record = mark_attendance(
            student=self.student, class_room=self.classroom,
            status=AttendanceRecord.Status.LATE, user=self.user,
            check_in_time=time(8, 10),
        )
        self.assertEqual(record.status, AttendanceRecord.Status.PRESENT)

    def test_zero_grace_flags_late_immediately(self) -> None:
        self._configure_attendance("08:00", grace=0)
        record = mark_attendance(
            student=self.student, class_room=self.classroom,
            status=AttendanceRecord.Status.PRESENT, user=self.user,
            check_in_time=time(8, 1),
        )
        self.assertEqual(record.status, AttendanceRecord.Status.LATE)

    def test_explicit_absent_respected_with_check_in(self) -> None:
        self._configure_attendance("08:00", grace=10)
        record = mark_attendance(
            student=self.student, class_room=self.classroom,
            status=AttendanceRecord.Status.ABSENT, user=self.user,
            check_in_time=time(8, 11),
        )
        self.assertEqual(record.status, AttendanceRecord.Status.ABSENT)

    def test_check_in_without_school_start_time_keeps_status(self) -> None:
        record = mark_attendance(
            student=self.student, class_room=self.classroom,
            status=AttendanceRecord.Status.PRESENT, user=self.user,
            check_in_time=time(8, 11),
        )
        self.assertEqual(record.status, AttendanceRecord.Status.PRESENT)
        self.assertEqual(record.check_in_time, time(8, 11))


class AttendanceViewTests(TestCase):
    """Verify attendance pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.student = Student.objects.create(
            admission_number="EBS-2025-0001", first_name="Ama", last_name="Serwaa", gender="F", date_of_birth="2013-01-01"
        )
        StudentEnrollment.objects.create(student=cls.student, academic_year=cls.year, class_room=cls.classroom)

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_attendance_list(self) -> None:
        response = self.client.get(reverse("attendance:list"))
        self.assertEqual(response.status_code, 200)

    def test_take_attendance_get(self) -> None:
        response = self.client.get(reverse("attendance:take_class", args=[self.classroom.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ama Serwaa")

    def test_teacher_sees_only_assigned_classes(self) -> None:
        from teachers.models import Teacher
        from teachers.services import assign_class

        teacher_user = User.objects.create_user(username="teacher", password="StrongPass123!")
        teacher = Teacher.objects.create(
            user=teacher_user, employee_number="TCH-2025-0001", first_name="Kofi", last_name="Annor"
        )
        classroom_b = ClassRoom.objects.create(level=self.level, name="Primary 5", code="P5")
        assign_class(teacher, self.classroom, self.year)
        assign_class(teacher, classroom_b, self.year)

        self.client.logout()
        self.client.force_login(teacher_user)
        response = self.client.get(reverse("attendance:take"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'value="{self.classroom.pk}"')
        self.assertContains(response, f'value="{classroom_b.pk}"')

    def test_teacher_excludes_unassigned_classes(self) -> None:
        from teachers.models import Teacher
        from teachers.services import assign_class

        teacher_user = User.objects.create_user(username="teacher", password="StrongPass123!")
        teacher = Teacher.objects.create(
            user=teacher_user, employee_number="TCH-2025-0001", first_name="Kofi", last_name="Annor"
        )
        classroom_b = ClassRoom.objects.create(level=self.level, name="Primary 5", code="P5")
        assign_class(teacher, self.classroom, self.year)

        self.client.logout()
        self.client.force_login(teacher_user)
        response = self.client.get(reverse("attendance:take"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'value="{self.classroom.pk}"')
        self.assertNotContains(response, f'value="{classroom_b.pk}"')

    def test_teacher_blocked_from_unassigned_class_url(self) -> None:
        from teachers.models import Teacher

        teacher_user = User.objects.create_user(username="teacher", password="StrongPass123!")
        Teacher.objects.create(
            user=teacher_user, employee_number="TCH-2025-0001", first_name="Kofi", last_name="Annor"
        )
        classroom_b = ClassRoom.objects.create(level=self.level, name="Primary 5", code="P5")

        self.client.logout()
        self.client.force_login(teacher_user)
        response = self.client.get(reverse("attendance:take_class", args=[classroom_b.pk]))
        self.assertRedirects(response, reverse("attendance:take"))

    def test_admin_sees_all_classes(self) -> None:
        from teachers.models import Teacher

        Teacher.objects.create(
            employee_number="TCH-2025-0001", first_name="Kofi", last_name="Annor"
        )
        classroom_b = ClassRoom.objects.create(level=self.level, name="Primary 5", code="P5")
        response = self.client.get(reverse("attendance:take"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'value="{self.classroom.pk}"')
        self.assertContains(response, f'value="{classroom_b.pk}"')

    def test_take_attendance_post(self) -> None:
        url = reverse("attendance:take_class", args=[self.classroom.pk])
        response = self.client.post(
            url,
            {
                "attendance-TOTAL_FORMS": "1",
                "attendance-INITIAL_FORMS": "0",
                "attendance-MIN_NUM_FORMS": "0",
                "attendance-MAX_NUM_FORMS": "1000",
                "attendance-0-status": "PRESENT",
                "attendance-0-remarks": "",
            },
        )
        self.assertRedirects(response, reverse("attendance:take_class", args=[self.classroom.pk]))
        self.assertTrue(AttendanceRecord.objects.filter(student=self.student).exists())

    def test_take_attendance_post_auto_flags_late(self) -> None:
        profile = SchoolProfile.get()
        profile.school_start_time = time(8, 0)
        profile.save()
        config = AcademicConfiguration.get()
        config.attendance_grace_minutes = 10
        config.save()

        url = reverse("attendance:take_class", args=[self.classroom.pk])
        response = self.client.post(
            url,
            {
                "attendance-TOTAL_FORMS": "1",
                "attendance-INITIAL_FORMS": "0",
                "attendance-MIN_NUM_FORMS": "0",
                "attendance-MAX_NUM_FORMS": "1000",
                "attendance-0-status": "PRESENT",
                "attendance-0-check_in_time": "08:11",
                "attendance-0-remarks": "",
            },
        )
        self.assertRedirects(response, reverse("attendance:take_class", args=[self.classroom.pk]))
        record = AttendanceRecord.objects.get(student=self.student)
        self.assertEqual(record.status, AttendanceRecord.Status.LATE)
        self.assertEqual(record.check_in_time, time(8, 11))

    def test_student_report(self) -> None:
        response = self.client.get(reverse("attendance:student_report", args=[self.student.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Attendance rate")

    def test_attendance_export(self) -> None:
        response = self.client.get(reverse("attendance:export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
