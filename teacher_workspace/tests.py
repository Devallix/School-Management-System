from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import AcademicYear
from teachers.models import Teacher

User = get_user_model()


class TeacherDashboardViewTests(TestCase):
    """Verify the teacher workspace renders for superusers."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_superuser_sees_teacher_list_paginated(self) -> None:
        Teacher.objects.bulk_create(
            Teacher(
                employee_number=f"T-{index:04d}",
                first_name=f"Teacher{index}",
                last_name="Staff",
                gender="M",
            )
            for index in range(21)
        )
        response = self.client.get(reverse("teacher_workspace:index"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["teachers"]), 20)
        self.assertTrue(response.context["page_obj"].has_other_pages)
        response = self.client.get(reverse("teacher_workspace:index"), {"page": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["teachers"]), 1)
