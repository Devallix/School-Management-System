"""Tests for the academics application."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import AcademicYear, ClassRoom, SchoolLevel, Subject, Term

User = get_user_model()


class AcademicModelTests(TestCase):
    """Verify academic structure models."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="admin", password="StrongPass123!")

    def test_only_one_current_academic_year(self) -> None:
        AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        AcademicYear.objects.create(name="2026/2027", start_date="2026-09-01", end_date="2027-07-31", is_current=True)
        self.assertEqual(AcademicYear.objects.filter(is_current=True).count(), 1)

    def test_only_one_current_term_per_year(self) -> None:
        year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31")
        Term.objects.create(academic_year=year, name="First Term", start_date="2025-09-01", end_date="2025-12-19", is_current=True)
        Term.objects.create(academic_year=year, name="Second Term", start_date="2026-01-12", end_date="2026-04-09", is_current=True)
        self.assertEqual(Term.objects.filter(is_current=True).count(), 1)


class AcademicViewTests(TestCase):
    """Verify academic CRUD pages respond correctly."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_superuser(username="admin", password="StrongPass123!")
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-07-31", is_current=True)
        cls.term = Term.objects.create(academic_year=cls.year, name="First Term", start_date="2025-09-01", end_date="2025-12-15", is_current=True)
        cls.level = SchoolLevel.objects.create(name="Primary", code="PRI")
        cls.classroom = ClassRoom.objects.create(level=cls.level, name="Primary 4", code="P4")
        cls.subject = Subject.objects.create(name="Mathematics", code="MATH")

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_year_list(self) -> None:
        response = self.client.get(reverse("academics:year_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "2025/2026")

    def test_year_create(self) -> None:
        response = self.client.post(
            reverse("academics:year_add"),
            {"name": "2026/2027", "start_date": "2026-09-01", "end_date": "2027-07-31"},
        )
        self.assertRedirects(response, reverse("academics:year_list"))
        self.assertTrue(AcademicYear.objects.filter(name="2026/2027").exists())

    def test_year_list_shows_delete_button(self) -> None:
        response = self.client.get(reverse("academics:year_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, reverse("academics:year_delete", args=[self.year.pk])
        )

    def test_year_delete(self) -> None:
        url = reverse("academics:year_delete", args=[self.year.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(url)
        self.assertRedirects(response, reverse("academics:year_list"))
        self.assertFalse(AcademicYear.objects.filter(pk=self.year.pk).exists())

    def test_term_list_shows_delete_button(self) -> None:
        response = self.client.get(reverse("academics:term_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "First Term")
        self.assertContains(
            response, reverse("academics:term_delete", args=[self.term.pk])
        )

    def test_term_delete(self) -> None:
        url = reverse("academics:term_delete", args=[self.term.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(url)
        self.assertRedirects(response, reverse("academics:term_list"))
        self.assertFalse(Term.objects.filter(pk=self.term.pk).exists())

    def test_class_list(self) -> None:
        response = self.client.get(reverse("academics:class_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Primary 4")

    def test_subject_toggle(self) -> None:
        response = self.client.get(reverse("academics:subject_toggle", args=[self.subject.pk]))
        self.assertRedirects(response, reverse("academics:subject_list"))
        self.subject.refresh_from_db()
        self.assertFalse(self.subject.is_active)
