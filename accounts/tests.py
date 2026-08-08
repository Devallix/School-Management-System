"""Tests for the accounts application."""

import base64
import tempfile

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from settings_app.models import SchoolProfile

from .forms import SchoolPasswordResetForm
from .models import Role

User = get_user_model()

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


class RoleModelTests(TestCase):
    """Verify the Role model behaves correctly."""

    def test_role_creation(self) -> None:
        role = Role.objects.create(name="Coordinator", description="Full access")
        self.assertEqual(str(role), "Coordinator")
        self.assertTrue(role.is_active)

    def test_role_name_unique(self) -> None:
        Role.objects.create(name="Auditor")
        with self.assertRaises(Exception):
            Role.objects.create(name="Auditor")


class CustomUserTests(TestCase):
    """Verify the custom user model works as expected."""

    def test_create_user(self) -> None:
        user = User.objects.create_user(
            username="principal",
            email="principal@ebenezer.edu.gh",
            password="StrongPass123!",
            first_name="John",
            last_name="Mensah",
        )
        self.assertEqual(user.username, "principal")
        self.assertEqual(user.get_full_name(), "John Mensah")
        self.assertTrue(user.check_password("StrongPass123!"))

    def test_display_role_fallback(self) -> None:
        user = User.objects.create_user(username="admin", password="StrongPass123!")
        self.assertEqual(user.display_role, "User")

    def test_display_role_assigned(self) -> None:
        role = Role.objects.create(name="Coordinator")
        user = User.objects.create_user(username="johndoe", password="StrongPass123!")
        user.role = role
        user.save()
        self.assertEqual(user.display_role, "Coordinator")


class AuthWorkflowTests(TestCase):
    """Verify login, logout, and password management flows."""

    def setUp(self) -> None:
        self.user = User.objects.create_user(
            username="teacher", password="StrongPass123!"
        )

    def test_login_required_redirects_anonymous(self) -> None:
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_login_success(self) -> None:
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "teacher", "password": "StrongPass123!"},
        )
        self.assertRedirects(response, reverse("dashboard:index"))

    def test_login_failure(self) -> None:
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "teacher", "password": "wrong-password"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password")

    def test_logout(self) -> None:
        self.client.force_login(self.user)
        response = self.client.get(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("accounts:login"))

    def test_password_change(self) -> None:
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("accounts:password_change"),
            {
                "old_password": "StrongPass123!",
                "new_password1": "NewStrongPass456!",
                "new_password2": "NewStrongPass456!",
            },
        )
        self.assertRedirects(response, reverse("accounts:password_change_done"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass456!"))

    def test_password_change_requires_login(self) -> None:
        response = self.client.get(reverse("accounts:password_change"))
        self.assertEqual(response.status_code, 302)

    def test_password_reset_page_loads(self) -> None:
        response = self.client.get(reverse("accounts:password_reset"))
        self.assertEqual(response.status_code, 200)

    def test_profile_requires_login(self) -> None:
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)

    def test_profile_update(self) -> None:
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": "Ama",
                "last_name": "Owusu",
                "email": "ama.owusu@ebenezer.edu.gh",
                "phone_number": "+233 24 000 0000",
                "address": "Cape Coast",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Ama")
        self.assertEqual(self.user.email, "ama.owusu@ebenezer.edu.gh")


class UserManagementTests(TestCase):
    """Verify role-gated user administration."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.principal_role = Role.objects.get(name="Principal")
        cls.principal = User.objects.create_user(
            username="principal",
            password="StrongPass123!",
            role=cls.principal_role,
        )
        cls.teacher = User.objects.create_user(
            username="teacher",
            password="StrongPass123!",
            first_name="Kwame",
            last_name="Asante",
        )
        cls.superuser = User.objects.create_superuser(
            username="root", email="root@ebenezer.edu.gh", password="StrongPass123!"
        )

    def test_user_list_requires_role(self) -> None:
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("accounts:user_list"))
        self.assertEqual(response.status_code, 403)

    def test_user_list_allowed_for_principal(self) -> None:
        self.client.force_login(self.principal)
        response = self.client.get(reverse("accounts:user_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "teacher")

    def test_user_list_allowed_for_superuser(self) -> None:
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("accounts:user_list"))
        self.assertEqual(response.status_code, 200)

    def test_user_list_search(self) -> None:
        self.client.force_login(self.principal)
        response = self.client.get(reverse("accounts:user_list"), {"q": "Kwame"})
        self.assertContains(response, "Kwame")
        self.assertNotContains(response, "root")

    def test_user_create_requires_role(self) -> None:
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("accounts:user_add"))
        self.assertEqual(response.status_code, 403)

    def test_user_create(self) -> None:
        self.client.force_login(self.principal)
        response = self.client.post(
            reverse("accounts:user_add"),
            {
                "username": "bursar",
                "first_name": "Efua",
                "last_name": "Mensah",
                "email": "bursar@ebenezer.edu.gh",
                "password1": "BursarPass123!",
                "password2": "BursarPass123!",
            },
        )
        self.assertRedirects(response, reverse("accounts:user_list"))
        self.assertTrue(User.objects.filter(username="bursar").exists())

    def test_user_detail_requires_role(self) -> None:
        self.client.force_login(self.teacher)
        response = self.client.get(reverse("accounts:user_detail", args=[self.teacher.pk]))
        self.assertEqual(response.status_code, 403)

    def test_superuser_create_can_set_is_superuser(self) -> None:
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("accounts:user_add"),
            {
                "username": "newroot",
                "first_name": "New",
                "last_name": "Root",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "is_superuser": "on",
            },
        )
        self.assertRedirects(response, reverse("accounts:user_list"))
        created = User.objects.get(username="newroot")
        self.assertTrue(created.is_superuser)

    def test_non_superuser_create_cannot_set_is_superuser(self) -> None:
        self.client.force_login(self.principal)
        response = self.client.post(
            reverse("accounts:user_add"),
            {
                "username": "sneaky",
                "first_name": "Sneaky",
                "last_name": "User",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "is_superuser": "on",
            },
        )
        self.assertRedirects(response, reverse("accounts:user_list"))
        created = User.objects.get(username="sneaky")
        self.assertFalse(created.is_superuser)

    def test_edit_form_hides_superuser_field_from_non_superuser(self) -> None:
        self.client.force_login(self.principal)
        response = self.client.get(reverse("accounts:user_edit", args=[self.teacher.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="is_superuser"')

    def test_superuser_edit_form_shows_superuser_field(self) -> None:
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("accounts:user_edit", args=[self.teacher.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="is_superuser"')

    def test_superuser_cannot_demote_self(self) -> None:
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("accounts:user_edit", args=[self.superuser.pk]),
            {
                "username": self.superuser.username,
                "is_superuser": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_superuser)


    def test_user_toggle_active(self) -> None:
        self.client.force_login(self.principal)
        response = self.client.get(
            reverse("accounts:user_toggle_active", args=[self.teacher.pk])
        )
        self.assertRedirects(response, reverse("accounts:user_list"))
        self.teacher.refresh_from_db()
        self.assertFalse(self.teacher.is_active)

    def test_user_cannot_deactivate_self(self) -> None:
        self.client.force_login(self.principal)
        response = self.client.get(
            reverse("accounts:user_toggle_active", args=[self.principal.pk])
        )
        self.assertRedirects(response, reverse("accounts:user_list"))
        self.principal.refresh_from_db()
        self.assertTrue(self.principal.is_active)

    def test_user_reset_password(self) -> None:
        self.client.force_login(self.principal)
        response = self.client.get(
            reverse("accounts:user_reset_password", args=[self.teacher.pk])
        )
        self.assertRedirects(response, reverse("accounts:user_list"))
        self.teacher.refresh_from_db()
        self.assertFalse(self.teacher.check_password("StrongPass123!"))


class PasswordResetEmailTests(TestCase):
    """Verify the password reset email embeds the school logo."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_user(
            username="joana",
            email="khalidatt002@gmail.com",
            password="StrongPass123!",
        )

    def setUp(self) -> None:
        self.media = tempfile.mkdtemp()
        self.media_override = override_settings(MEDIA_ROOT=self.media)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)

    def _send_reset_email(self):
        profile = SchoolProfile.get()
        profile.logo = SimpleUploadedFile("logo.png", PNG_1X1, content_type="image/png")
        profile.save()
        form = SchoolPasswordResetForm({"email": "khalidatt002@gmail.com"})
        self.assertTrue(form.is_valid())
        form.send_mail(
            "accounts/password_reset_subject.txt",
            "accounts/password_reset_email.txt",
            {
                "email": self.user.email,
                "domain": "testserver",
                "site_name": "testserver",
                "uid": "bm9wZQ",
                "token": "abc123",
                "user": self.user,
                "protocol": "http",
                "school_profile": profile,
            },
            None,
            self.user.email,
            html_email_template_name="accounts/password_reset_email.html",
        )
        return mail.outbox[0]

    def test_reset_email_uses_html_with_embedded_logo(self) -> None:
        message = self._send_reset_email()
        self.assertIn("text/html", [ctype for _, ctype in message.alternatives])
        html = message.alternatives[0][0]
        self.assertIn("cid:school_logo", html)
        self.assertIn("Ebenezer Educational Centre", html)
        self.assertIn("Reset Password", html)
        self.assertEqual(len(message.attachments), 1)
        image = message.attachments[0]
        self.assertEqual(image.get_content_type(), "image/png")
        self.assertEqual(image["Content-ID"], "<school_logo>")
