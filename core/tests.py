"""Tests for the core application."""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.template import Context, Template
from django.test import RequestFactory, TestCase
from django.urls import reverse

from academics.models import ClassRoom, SchoolLevel, Subject
from settings_app.models import AcademicConfiguration, PasswordPolicy, SchoolProfile, SystemPreference

from .context_processors import notifications
from .models import Notification
from .services import notify_role, notify_user


class SeedDataCommandTests(TestCase):
    """Verify the seed_data management command is idempotent and complete."""

    def test_seed_creates_foundational_data(self) -> None:
        call_command("seed_data")
        self.assertGreaterEqual(SchoolLevel.objects.count(), 3)
        self.assertGreaterEqual(ClassRoom.objects.count(), 11)
        self.assertGreaterEqual(Subject.objects.count(), 9)
        self.assertTrue(SystemPreference.objects.filter(key="maintenance_mode").exists())
        self.assertEqual(SchoolProfile.objects.count(), 1)
        self.assertEqual(AcademicConfiguration.objects.count(), 1)
        self.assertEqual(PasswordPolicy.objects.count(), 1)

    def test_seed_is_idempotent(self) -> None:
        call_command("seed_data")
        first_counts = (SchoolLevel.objects.count(), ClassRoom.objects.count(), Subject.objects.count(), SystemPreference.objects.count())
        call_command("seed_data")
        second_counts = (SchoolLevel.objects.count(), ClassRoom.objects.count(), Subject.objects.count(), SystemPreference.objects.count())
        self.assertEqual(first_counts, second_counts)


class CoreExtrasFilterTests(TestCase):
    """Verify the shared template filters."""

    def test_get_attr(self) -> None:
        subject = Subject.objects.create(name="Maths", code="M1")
        template = Template("{% load core_extras %}{{ value|get_attr:'name' }}")
        self.assertEqual(template.render(Context({"value": subject})), "Maths")

    def test_get_attr_callable_and_dotted(self) -> None:
        subject = Subject.objects.create(name="English", code="E1")
        template = Template("{% load core_extras %}{{ value|get_attr:'name.upper' }}")
        self.assertEqual(template.render(Context({"value": subject})), "ENGLISH")

    def test_get_attr_missing_returns_empty(self) -> None:
        subject = Subject.objects.create(name="Science", code="S1")
        template = Template("{% load core_extras %}{{ value|get_attr:'nope' }}")
        self.assertEqual(template.render(Context({"value": subject})), "")

    def test_get_item(self) -> None:
        template = Template("{% load core_extras %}{{ value|get_item:'key' }}")
        self.assertEqual(template.render(Context({"value": {"key": "found"}})), "found")

    def test_split(self) -> None:
        template = Template("{% load core_extras %}{% for part in value|split:',' %}[{{ part }}]{% endfor %}")
        self.assertEqual(template.render(Context({"value": "a, b, c"})), "[a][b][c]")

    def test_split_empty(self) -> None:
        template = Template("{% load core_extras %}{{ value|split:','|length }}")
        self.assertEqual(template.render(Context({"value": ""})), "0")


class NotificationModelTests(TestCase):
    """Verify the Notification model behaviour."""

    def setUp(self) -> None:
        self.user = get_user_model().objects.create_user(username="recipient", password="pass1234")

    def test_create_and_mark_read(self) -> None:
        notification = Notification.objects.create(recipient=self.user, title="Hello", message="World")
        self.assertFalse(notification.is_read)
        notification.mark_read()
        self.assertTrue(notification.is_read)

    def test_ordering_newest_first(self) -> None:
        first = Notification.objects.create(recipient=self.user, title="One")
        second = Notification.objects.create(recipient=self.user, title="Two")
        self.assertQuerySetEqual(
            Notification.objects.all(),
            [second, first],
        )


class NotificationServiceTests(TestCase):
    """Verify notify_user and notify_role helpers."""

    def setUp(self) -> None:
        from accounts.models import Role

        self.role = Role.objects.create(name="Bursar")
        self.user = get_user_model().objects.create_user(
            username="bursar1", password="pass1234", role=self.role
        )

    def test_notify_user_creates_notification(self) -> None:
        notification = notify_user(recipient=self.user, title="Payment", message="Received", link="/finance/")
        self.assertEqual(Notification.objects.count(), 1)
        self.assertEqual(notification.recipient, self.user)
        self.assertEqual(notification.link, "/finance/")
        self.assertFalse(notification.is_read)

    def test_notify_role_targets_active_users_only(self) -> None:
        inactive = get_user_model().objects.create_user(
            username="bursar2", password="pass1234", role=self.role, is_active=False
        )
        sent = notify_role(role_name="Bursar", title="New term", message="Fees due.")
        self.assertEqual(sent, 1)
        self.assertEqual(Notification.objects.filter(recipient=self.user).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=inactive).count(), 0)

    def test_notify_role_unknown_role_sends_nothing(self) -> None:
        sent = notify_role(role_name="Nobody", title="Ghost", message="Nothing.")
        self.assertEqual(sent, 0)
        self.assertEqual(Notification.objects.count(), 0)


class NotificationViewTests(TestCase):
    """Verify the notification list and read-toggling views."""

    def setUp(self) -> None:
        self.user = get_user_model().objects.create_user(username="owner", password="pass1234")
        self.other = get_user_model().objects.create_user(username="stranger", password="pass1234")
        Notification.objects.create(recipient=self.user, title="Mine", is_read=False)
        Notification.objects.create(recipient=self.user, title="Read one", is_read=True)
        Notification.objects.create(recipient=self.other, title="Theirs", is_read=False)
        self.client.force_login(self.user)

    def test_list_requires_login(self) -> None:
        self.client.logout()
        response = self.client.get(reverse("core:notification_list"))
        self.assertEqual(response.status_code, 302)

    def test_list_shows_own_notifications_only(self) -> None:
        response = self.client.get(reverse("core:notification_list"))
        self.assertEqual(response.status_code, 200)
        titles = [n.title for n in response.context["notifications"]]
        self.assertIn("Mine", titles)
        self.assertIn("Read one", titles)
        self.assertNotIn("Theirs", titles)

    def test_list_filters_by_status(self) -> None:
        response = self.client.get(reverse("core:notification_list"), {"status": "unread"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([n.title for n in response.context["notifications"]], ["Mine"])

    def test_mark_read(self) -> None:
        notification = Notification.objects.get(title="Mine")
        response = self.client.post(
            reverse("core:notification_mark_read", args=[notification.pk]),
            {"next": reverse("core:notification_list")},
        )
        self.assertRedirects(response, reverse("core:notification_list"))
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

    def test_mark_read_denied_for_other_users_notification(self) -> None:
        theirs = Notification.objects.get(title="Theirs")
        response = self.client.post(reverse("core:notification_mark_read", args=[theirs.pk]))
        self.assertEqual(response.status_code, 404)
        theirs.refresh_from_db()
        self.assertFalse(theirs.is_read)

    def test_mark_all_read(self) -> None:
        response = self.client.post(
            reverse("core:notification_mark_all_read"),
            {"next": reverse("core:notification_list")},
        )
        self.assertRedirects(response, reverse("core:notification_list"))
        self.assertEqual(Notification.objects.filter(recipient=self.user, is_read=False).count(), 0)


class NotificationContextProcessorTests(TestCase):
    """Verify the navbar context processor."""

    def test_anonymous_user_gets_empty_context(self) -> None:
        request = RequestFactory().get("/")
        context = notifications(request)
        self.assertEqual(context["notification_count"], 0)
        self.assertEqual(context["recent_notifications"], [])

    def test_authenticated_user_gets_count_and_recent(self) -> None:
        user = get_user_model().objects.create_user(username="owner", password="pass1234")
        Notification.objects.create(recipient=user, title="One")
        Notification.objects.create(recipient=user, title="Two")
        request = RequestFactory().get("/")
        request.user = user
        context = notifications(request)
        self.assertEqual(context["notification_count"], 2)
        self.assertEqual([n.title for n in context["recent_notifications"]], ["Two", "One"])
