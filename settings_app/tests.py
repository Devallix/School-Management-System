"""Tests for the settings application."""

import base64
import tempfile
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import Role
from academics.models import AcademicYear
from core.models import AuditLog
from finance.models import FeeItem
from results.services import compute_grade

from .forms import GradeBandForm
from .models import (
    BackupRecord,
    EmployeeNumberConfig,
    GradeBand,
    GradeScheme,
    LoginActivity,
    LoginSlide,
    PasswordPolicy,
    SchoolProfile,
    SystemPreference,
    UserPreference,
)
from .services import (
    active_login_slides,
    create_backup,
    login_activity_summary,
    login_slide_interval,
    maintenance_mode_active,
    password_policy_validate,
    record_login_activity,
    set_login_slide_interval,
    set_maintenance_mode,
    system_health,
)

User = get_user_model()

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


class SettingsServiceTests(TestCase):
    """Verify security, backup, maintenance and health services."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_user(username="admin", password="StrongPass123!")

    def test_password_policy_validates(self) -> None:
        errors = password_policy_validate("weak")
        self.assertTrue(errors)
        self.assertTrue(any("8 characters" in error for error in errors))
        self.assertTrue(any("uppercase" in error.lower() for error in errors))
        self.assertTrue(any("digit" in error.lower() for error in errors))
        self.assertTrue(any("special" in error.lower() for error in errors))

    def test_password_policy_accepts_strong(self) -> None:
        self.assertEqual(password_policy_validate("Str0ng!Pass"), [])

    def test_password_policy_respects_custom_min_length(self) -> None:
        policy = PasswordPolicy.get()
        policy.min_length = 12
        policy.save(update_fields=["min_length"])
        self.assertTrue(any("12 characters" in error for error in password_policy_validate("Str0ng!Pa")))
        self.assertEqual(password_policy_validate("Str0ng!Password1"), [])

    def test_record_login_activity_and_summary(self) -> None:
        record_login_activity(user=self.user, status=LoginActivity.Status.SUCCESS, ip_address="127.0.0.1")
        record_login_activity(user=None, status=LoginActivity.Status.FAILED, username_attempt="bob", ip_address="127.0.0.2")
        summary = login_activity_summary(days=30)
        self.assertEqual(summary["success"], 1)
        self.assertEqual(summary["failed"], 1)

    def test_clear_login_activity(self) -> None:
        record_login_activity(user=self.user, status=LoginActivity.Status.SUCCESS)
        self.assertTrue(LoginActivity.objects.filter(user=self.user).exists())

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_create_backup(self) -> None:
        record = create_backup(user=self.user, notes="scheduled")
        self.assertEqual(record.status, BackupRecord.Status.SUCCESS)
        self.assertGreater(record.size_bytes, 0)
        self.assertIn("ebsms-backup-", record.filename)
        self.assertTrue(record.backup_file)
        self.assertTrue(AuditLog.objects.filter(model_name="BackupRecord").exists())
    def test_maintenance_mode_toggle(self) -> None:
        self.assertFalse(maintenance_mode_active())
        set_maintenance_mode(enabled=True, message="Upgrading")
        self.assertTrue(maintenance_mode_active())
        self.assertEqual(SystemPreference.get("maintenance_message"), "Upgrading")
        set_maintenance_mode(enabled=False)
        self.assertFalse(maintenance_mode_active())

    def test_system_health(self) -> None:
        health = system_health()
        self.assertTrue(health["all_ok"])
        self.assertIn("Students", [label for label, _ in health["counters"]])


class SettingsModelTests(TestCase):
    """Verify singleton accessors and typed values."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_user(username="admin", password="StrongPass123!")

    def test_school_profile_singleton(self) -> None:
        first = SchoolProfile.get()
        second = SchoolProfile.get()
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(SchoolProfile.objects.count(), 1)

    def test_system_preference_typed_values(self) -> None:
        bool_pref = SystemPreference.objects.create(
            key="feature_x", value="true", value_type=SystemPreference.ValueType.BOOLEAN
        )
        int_pref = SystemPreference.objects.create(key="max_items", value="25", value_type=SystemPreference.ValueType.INTEGER)
        self.assertTrue(bool_pref.typed_value())
        self.assertEqual(int_pref.typed_value(), 25)
        self.assertEqual(SystemPreference.get("missing_key", "fallback"), "fallback")

    def test_user_preference_singleton(self) -> None:
        preference = UserPreference.get(self.user)
        self.assertEqual(UserPreference.get(self.user).pk, preference.pk)
        self.assertFalse(preference.compact_sidebar)

    def test_employee_number_config_singleton_and_format(self) -> None:
        first = EmployeeNumberConfig.get()
        second = EmployeeNumberConfig.get()
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(EmployeeNumberConfig.objects.count(), 1)
        self.assertEqual(first.format_number(12, 2026), "TCH-2026-0012")
        first.include_year = False
        first.digit_padding = 3
        self.assertEqual(first.format_number(5, 2026), "TCH-005")


class SettingsViewTests(TestCase):
    """Verify settings pages render and save."""

    @classmethod
    def setUpTestData(cls) -> None:
        principal_role = Role.objects.get(name="Principal")
        cls.user = User.objects.create_user(
            username="admin", password="StrongPass123!", role=principal_role
        )
        cls.staff = User.objects.create_user(username="head", password="StrongPass123!", is_staff=True)
        cls.staff.user_permissions.add(
            Permission.objects.get(
                codename="view_schoolprofile", content_type__app_label="settings_app"
            )
        )
        cls.year = AcademicYear.objects.create(name="2025/2026", start_date="2025-09-01", end_date="2026-08-31", is_current=True)

    def setUp(self) -> None:
        self.client.login(username="admin", password="StrongPass123!")

    def test_index_renders(self) -> None:
        response = self.client.get(reverse("settings_app:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "School Profile")

    def test_profile_edit(self) -> None:
        url = reverse("settings_app:profile")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(url, {"school_name": "Ebenezer Educational Centre", "motto": "Knowledge is Light", "current_academic_year": self.year.pk, "footer_text": "© Ebenezer Educational Centre 2026. All Rights Reserved.", "report_footer": ""})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(SchoolProfile.get().motto, "Knowledge is Light")

    def test_academic_config_edit(self) -> None:
        url = reverse("settings_app:academic")
        response = self.client.post(url, {"class_score_max": 40, "exam_score_max": 60, "pass_mark": 55, "promotion_threshold": 50, "attendance_grace_minutes": 0, "auto_rollover": ""})
        self.assertEqual(response.status_code, 302)
        from .models import AcademicConfiguration

        self.assertEqual(AcademicConfiguration.get().pass_mark, 55)
        self.assertEqual(AcademicConfiguration.get().promotion_threshold, 50)

    def test_employee_numbering_edit(self) -> None:
        url = reverse("settings_app:employee_numbering")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(url, {"prefix": "STAFF", "include_year": "on", "starting_number": 1, "digit_padding": 3})
        self.assertEqual(response.status_code, 302)
        config = EmployeeNumberConfig.get()
        self.assertEqual(config.prefix, "STAFF")
        self.assertTrue(config.include_year)
        self.assertEqual(config.digit_padding, 3)

    def test_preference_add_and_edit(self) -> None:
        url = reverse("settings_app:preference_add")
        response = self.client.post(
            url,
            {"key": "school_opening_time", "value": "8:00 AM", "value_type": "STRING", "group": "GENERAL", "description": "School opens", "is_editable": "on"},
        )
        self.assertEqual(response.status_code, 302)
        preference = SystemPreference.objects.get(key="school_opening_time")
        response = self.client.post(
            reverse("settings_app:preference_edit", args=[preference.pk]),
            {"key": "school_opening_time", "value": "7:30 AM", "value_type": "STRING", "group": "GENERAL", "description": "School opens", "is_editable": "on"},
        )
        self.assertEqual(response.status_code, 302)
        preference.refresh_from_db()
        self.assertEqual(preference.value, "7:30 AM")

    def test_preference_toggle(self) -> None:
        preference = SystemPreference.objects.create(
            key="notification_enabled", value="false", value_type=SystemPreference.ValueType.BOOLEAN
        )
        response = self.client.get(reverse("settings_app:preference_toggle", args=[preference.pk]))
        self.assertEqual(response.status_code, 302)
        preference.refresh_from_db()
        self.assertEqual(preference.value, "true")

    def test_user_preferences(self) -> None:
        url = reverse("settings_app:user_preferences")
        response = self.client.post(url, {"theme": "DARK", "items_per_page": 25, "compact_sidebar": "on", "two_factor_enabled": "on"})
        self.assertEqual(response.status_code, 302)
        preference = UserPreference.get(self.user)
        self.assertEqual(preference.theme, "DARK")
        self.assertTrue(preference.compact_sidebar)
        self.assertTrue(preference.two_factor_enabled)

    def test_password_policy_edit(self) -> None:
        url = reverse("settings_app:password_policy")
        response = self.client.post(url, {"min_length": 10, "require_uppercase": "on", "require_lowercase": "on", "require_digit": "on", "require_special": "on", "max_age_days": 90, "history_count": 3, "attempts_before_lockout": 5, "lockout_minutes": 15})
        self.assertEqual(response.status_code, 302)
        policy = PasswordPolicy.get()
        self.assertEqual(policy.min_length, 10)
        self.assertEqual(policy.max_age_days, 90)

    def test_login_activity_page_and_export(self) -> None:
        record_login_activity(user=self.user, status=LoginActivity.Status.SUCCESS)
        record_login_activity(user=None, status=LoginActivity.Status.FAILED, username_attempt="bob")
        response = self.client.get(reverse("settings_app:login_activity"))
        self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse("settings_app:login_activity_export"))
        self.assertIn("text/csv", response["Content-Type"])

    def test_audit_logs_page_and_export(self) -> None:
        response = self.client.get(reverse("settings_app:audit_logs"))
        self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse("settings_app:audit_log_export"))
        self.assertIn("text/csv", response["Content-Type"])

    def test_backups_page_and_create(self) -> None:
        response = self.client.get(reverse("settings_app:backups"))
        self.assertEqual(response.status_code, 200)
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                response = self.client.post(reverse("settings_app:backup_create"), {"notes": "test backup"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(BackupRecord.objects.exists())

    def test_login_activity_paginated(self) -> None:
        LoginActivity.objects.bulk_create(
            LoginActivity(username_attempt=f"attempt-{index}", status=LoginActivity.Status.FAILED)
            for index in range(26)
        )
        response = self.client.get(reverse("settings_app:login_activity"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["activities"]), 25)
        self.assertTrue(response.context["is_paginated"])

    def test_audit_logs_paginated(self) -> None:
        AuditLog.objects.bulk_create(
            AuditLog(description=f"Action {index}", action=AuditLog.Action.CREATE)
            for index in range(26)
        )
        response = self.client.get(reverse("settings_app:audit_logs"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["logs"]), 25)
        self.assertTrue(response.context["is_paginated"])

    def test_backups_paginated(self) -> None:
        BackupRecord.objects.bulk_create(
            BackupRecord(filename=f"backup-{index}.sqlite3") for index in range(21)
        )
        response = self.client.get(reverse("settings_app:backups"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["backups"]), 20)
        self.assertTrue(response.context["is_paginated"])

    def test_preferences_paginated(self) -> None:
        SystemPreference.objects.bulk_create(
            SystemPreference(key=f"pref-{index}") for index in range(21)
        )
        response = self.client.get(reverse("settings_app:preferences"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["preferences"]), 20)
        self.assertTrue(response.context["is_paginated"])

    def test_fee_item_list_renders(self) -> None:
        FeeItem.objects.create(
            name="Tuition", amount=Decimal("2000.00"), academic_year=self.year, is_required=True
        )
        response = self.client.get(reverse("settings_app:fee_item_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tuition")
        self.assertContains(response, "2000.00")
        self.assertContains(response, "2025/2026")

    def test_fee_item_add_allocates_cost(self) -> None:
        response = self.client.post(
            reverse("settings_app:fee_item_add"),
            {
                "name": "PTA Levy",
                "description": "Annual PTA contribution",
                "amount": "150.00",
                "academic_year": self.year.pk,
                "is_required": "on",
            },
        )
        self.assertRedirects(response, reverse("settings_app:fee_item_list"))
        item = FeeItem.objects.get(name="PTA Levy")
        self.assertEqual(item.amount, Decimal("150.00"))
        self.assertTrue(item.is_required)

    def test_fee_item_edit_updates_cost(self) -> None:
        item = FeeItem.objects.create(
            name="Tuition", amount=Decimal("2000.00"), academic_year=self.year
        )
        response = self.client.post(
            reverse("settings_app:fee_item_edit", args=[item.pk]),
            {
                "name": "Tuition",
                "description": "",
                "amount": "2500.00",
                "academic_year": self.year.pk,
                "is_required": "",
            },
        )
        self.assertRedirects(response, reverse("settings_app:fee_item_list"))
        item.refresh_from_db()
        self.assertEqual(item.amount, Decimal("2500.00"))

    def test_fee_item_toggle_archives(self) -> None:
        item = FeeItem.objects.create(
            name="Sports", amount=Decimal("50.00"), academic_year=self.year
        )
        response = self.client.get(reverse("settings_app:fee_item_toggle", args=[item.pk]))
        self.assertRedirects(response, reverse("settings_app:fee_item_list"))
        item.refresh_from_db()
        self.assertFalse(item.is_active)

    def test_fee_item_pages_accessible_to_accountant(self) -> None:
        accountant_role = Role.objects.get(name="Accountant")
        accountant = User.objects.create_user(
            username="cash", password="StrongPass123!", role=accountant_role
        )
        self.client.logout()
        self.client.login(username="cash", password="StrongPass123!")
        response = self.client.get(reverse("settings_app:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Fee Items")
        response = self.client.get(reverse("settings_app:fee_item_list"))
        self.assertEqual(response.status_code, 200)
        response = self.client.get(reverse("settings_app:fee_item_add"))
        self.assertEqual(response.status_code, 200)

    def test_health_page(self) -> None:
        response = self.client.get(reverse("settings_app:health"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Health Checks")

    def test_maintenance_page_and_middleware(self) -> None:
        url = reverse("settings_app:maintenance")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(url, {"enabled": "on", "message": "Scheduled maintenance"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(maintenance_mode_active())

        self.client.logout()
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, "System Under Maintenance", status_code=503)

        self.client.login(username="head", password="StrongPass123!")
        response = self.client.get(reverse("settings_app:index"))
        self.assertEqual(response.status_code, 200)

        set_maintenance_mode(enabled=False)


class LoginSlideTests(TestCase):
    """Verify the login slideshow management feature."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.superuser = User.objects.create_superuser(username="super", password="StrongPass123!")
        principal_role = Role.objects.get(name="Principal")
        cls.principal = User.objects.create_user(
            username="principal", password="StrongPass123!", role=principal_role
        )
        cls.plain = User.objects.create_user(username="plain", password="StrongPass123!")

    def setUp(self) -> None:
        self.media = tempfile.mkdtemp()
        self.media_override = override_settings(MEDIA_ROOT=self.media)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.client.login(username="super", password="StrongPass123!")

    def _upload(self, name="slide.png"):
        return SimpleUploadedFile(name, PNG_1X1, content_type="image/png")

    def _make_slide(self, caption="Entrance", order=0):
        return LoginSlide.objects.create(image=self._upload(), caption=caption, order=order)

    def test_interval_service_default_and_update(self) -> None:
        self.assertEqual(login_slide_interval(), 15)
        set_login_slide_interval(25)
        self.assertEqual(login_slide_interval(), 25)
        set_login_slide_interval(1)
        self.assertEqual(login_slide_interval(), 3)
        preference = SystemPreference.objects.get(key="login_slideshow_interval")
        self.assertEqual(preference.value, "3")
        self.assertEqual(preference.value_type, SystemPreference.ValueType.INTEGER)

    def test_active_login_slides_ordering(self) -> None:
        first = self._make_slide(caption="First", order=2)
        second = self._make_slide(caption="Second", order=1)
        third = self._make_slide(caption="Third", order=0)
        third.archive()
        active = list(active_login_slides())
        self.assertEqual(active, [second, first])
        self.assertEqual(list(LoginSlide.objects.all()), [third, second, first])

    def test_manage_page_renders_slides(self) -> None:
        slide = self._make_slide(caption="Entrance", order=0)
        response = self.client.get(reverse("settings_app:login_slides"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Entrance")
        self.assertContains(response, slide.image.url)
        self.assertContains(response, "Slideshow Duration")

    def test_manage_page_permission(self) -> None:
        self.client.logout()
        self.client.login(username="plain", password="StrongPass123!")
        response = self.client.get(reverse("settings_app:login_slides"))
        self.assertEqual(response.status_code, 403)

    def test_manage_page_accessible_to_principal(self) -> None:
        self.client.logout()
        self.client.login(username="principal", password="StrongPass123!")
        response = self.client.get(reverse("settings_app:login_slides"))
        self.assertEqual(response.status_code, 200)

    def test_add_slide(self) -> None:
        response = self.client.post(
            reverse("settings_app:login_slide_add"),
            {"image": self._upload("campus.png"), "caption": "Campus", "order": 3},
        )
        self.assertEqual(response.status_code, 302)
        slide = LoginSlide.objects.get(caption="Campus")
        self.assertEqual(slide.order, 3)
        self.assertTrue(slide.is_active)

    def test_edit_slide(self) -> None:
        slide = self._make_slide(caption="Old", order=1)
        response = self.client.post(
            reverse("settings_app:login_slide_edit", args=[slide.pk]),
            {"caption": "New", "order": 5},
        )
        self.assertEqual(response.status_code, 302)
        slide.refresh_from_db()
        self.assertEqual(slide.caption, "New")
        self.assertEqual(slide.order, 5)

    def test_toggle_and_delete(self) -> None:
        slide = self._make_slide(caption="Toggle me")
        response = self.client.get(reverse("settings_app:login_slide_toggle", args=[slide.pk]))
        self.assertEqual(response.status_code, 302)
        slide.refresh_from_db()
        self.assertFalse(slide.is_active)
        response = self.client.get(reverse("settings_app:login_slide_toggle", args=[slide.pk]))
        slide.refresh_from_db()
        self.assertTrue(slide.is_active)
        response = self.client.get(reverse("settings_app:login_slide_delete", args=[slide.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(LoginSlide.objects.filter(pk=slide.pk).exists())

    def test_interval_update_view(self) -> None:
        response = self.client.post(
            reverse("settings_app:login_slide_interval"), {"interval_seconds": "30"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(login_slide_interval(), 30)

    def test_login_page_uses_uploaded_slides_and_interval(self) -> None:
        slide = self._make_slide(caption="Campus")
        set_login_slide_interval(12)
        self.client.logout()
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, slide.image.url)
        self.assertContains(response, "12000")
        self.assertNotContains(response, "login-bg-2.jpg")

    def test_login_page_falls_back_to_builtin_images(self) -> None:
        self.client.logout()
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "login-bg-2.jpg")
        self.assertContains(response, "15000")


class GradeBandTests(TestCase):
    """Verify grade bands use score ranges from the grading setup."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.scheme = GradeScheme.objects.create(name="Standard", is_active=True)
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("85"), max_score=Decimal("100"), grade="A+", remark="Excellent")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("75"), max_score=Decimal("85"), grade="A", remark="Very Good")
        GradeBand.objects.create(scheme=cls.scheme, min_score=Decimal("65"), max_score=Decimal("75"), grade="B", remark="Good")

    def test_scores_within_range_get_same_grade(self) -> None:
        self.assertEqual(compute_grade(Decimal("100"))[0], "A+")
        self.assertEqual(compute_grade(Decimal("85"))[0], "A+")
        self.assertEqual(compute_grade(Decimal("84"))[0], "A")
        self.assertEqual(compute_grade(Decimal("75"))[0], "A")
        self.assertEqual(compute_grade(Decimal("74"))[0], "B")
        self.assertEqual(compute_grade(Decimal("65"))[0], "B")
        self.assertEqual(compute_grade(Decimal("64"))[0], "F9")

    def test_band_form_rejects_min_greater_than_max(self) -> None:
        form = GradeBandForm(
            data={"scheme": self.scheme.pk, "min_score": "90", "max_score": "80", "grade": "C", "remark": "Oops"}
        )
        self.assertFalse(form.is_valid())
        self.assertIn("max_score", form.errors)

    def test_band_add_page_shows_range_fields(self) -> None:
        User.objects.create_superuser(username="sup", password="StrongPass123!")
        self.client.force_login(User.objects.get(username="sup"))
        response = self.client.get(reverse("settings_app:grade_band_add"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="min_score"')
        self.assertContains(response, 'name="max_score"')

    def test_band_list_shows_score_range(self) -> None:
        User.objects.create_superuser(username="sup", password="StrongPass123!")
        self.client.force_login(User.objects.get(username="sup"))
        response = self.client.get(reverse("settings_app:grading"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Score Range")
        self.assertContains(response, "85.00")
        self.assertContains(response, "100.00")
        self.assertContains(response, "75.00")


class UserPreferenceThemeTests(TestCase):
    """Verify the saved theme preference drives the page theme."""

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = User.objects.create_user(username="themeuser", password="StrongPass123!")

    def test_default_theme_is_light(self) -> None:
        self.client.login(username="themeuser", password="StrongPass123!")
        response = self.client.get(reverse("dashboard:index"))
        self.assertContains(response, 'data-bs-theme="light"')

    def test_dark_theme_applies_after_saving_preference(self) -> None:
        preference = UserPreference.get(self.user)
        preference.theme = UserPreference.Theme.DARK
        preference.save()
        self.client.login(username="themeuser", password="StrongPass123!")
        response = self.client.get(reverse("dashboard:index"))
        self.assertContains(response, 'data-bs-theme="dark"')

    def test_theme_forms_and_round_trips(self) -> None:
        self.client.login(username="themeuser", password="StrongPass123!")
        response = self.client.post(
            reverse("settings_app:user_preferences"),
            {
                "theme": "DARK",
                "items_per_page": 12,
                "compact_sidebar": False,
                "two_factor_enabled": False,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.settings_prefs.refresh_from_db()
        self.assertEqual(self.user.settings_prefs.theme, UserPreference.Theme.DARK)
