"""Tests for the dashboard application."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class DashboardViewTests(TestCase):
    """Verify dashboard access control."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(username="admin", password="StrongPass123!")

    def test_dashboard_requires_login(self) -> None:
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_loads_for_authenticated_user(self) -> None:
        self.client.login(username="admin", password="StrongPass123!")
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard/index.html")
