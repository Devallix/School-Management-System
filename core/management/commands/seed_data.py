"""Seed foundational EBSMS data.

Creates school levels, classes, subjects, default system preferences and
ensures the settings singletons exist. Safe to run repeatedly (idempotent).
"""

from django.core.management.base import BaseCommand

from academics.models import ClassRoom, SchoolLevel, Subject
from settings_app.models import (
    AcademicConfiguration,
    AdmissionNumberConfig,
    PasswordPolicy,
    SchoolProfile,
    SystemPreference,
)

LEVELS = [
    {"name": "Kindergarten", "code": "KG", "classes": ["KG 1", "KG 2"]},
    {"name": "Primary", "code": "PRY", "classes": ["Basic 1", "Basic 2", "Basic 3", "Basic 4", "Basic 5", "Basic 6"]},
    {"name": "Junior High School", "code": "JHS", "classes": ["Basic 7", "Basic 8", "Basic 9"]},
]

SUBJECTS = [
    ("Mathematics", "MATH", True),
    ("English Language", "ENG", True),
    ("Science", "SCI", True),
    ("Social Studies", "SOS", True),
    ("Creative Arts", "CRA", False),
    ("Ghanaian Language (Twi)", "TWI", False),
    ("Religious & Moral Education", "RME", False),
    ("ICT", "ICT", False),
    ("Physical Education", "PED", False),
]

PREFERENCES = [
    ("maintenance_mode", "false", SystemPreference.ValueType.BOOLEAN, SystemPreference.Group.GENERAL, "Blocks non-staff access while enabled."),
    ("maintenance_message", "", SystemPreference.ValueType.STRING, SystemPreference.Group.GENERAL, "Message shown on the maintenance page."),
    ("school_opening_time", "8:00 AM", SystemPreference.ValueType.STRING, SystemPreference.Group.GENERAL, "Official school opening time."),
    ("email_notifications", "true", SystemPreference.ValueType.BOOLEAN, SystemPreference.Group.NOTIFICATION, "Send email notifications for key events."),
    ("sms_notifications", "false", SystemPreference.ValueType.BOOLEAN, SystemPreference.Group.NOTIFICATION, "Send SMS notifications (requires provider)."),
]


class Command(BaseCommand):
    help = "Seed foundational data: school levels, classes, subjects, preferences."

    def handle(self, *args, **options):
        levels = 0
        for level_data in LEVELS:
            level, created = SchoolLevel.objects.get_or_create(
                code=level_data["code"],
                defaults={"name": level_data["name"]},
            )
            if created:
                levels += 1
            for class_name in level_data["classes"]:
                ClassRoom.objects.get_or_create(
                    level=level,
                    code=_class_code(level_data["code"], class_name),
                    defaults={"name": class_name},
                )

        subjects = 0
        for name, code, is_core in SUBJECTS:
            _, created = Subject.objects.get_or_create(code=code, defaults={"name": name, "is_core": is_core})
            if created:
                subjects += 1

        preferences = 0
        for key, value, value_type, group, description in PREFERENCES:
            _, created = SystemPreference.objects.get_or_create(
                key=key,
                defaults={
                    "value": value,
                    "value_type": value_type,
                    "group": group,
                    "description": description,
                },
            )
            if created:
                preferences += 1

        SchoolProfile.get()
        AcademicConfiguration.get()
        AdmissionNumberConfig.get()
        PasswordPolicy.get()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {levels} new level(s), {subjects} new subject(s), {preferences} new preference(s)."
            )
        )


def _class_code(level_code: str, class_name: str) -> str:
    """Derive a stable, unique class code, e.g. PRY-BASIC-1."""
    number = "".join(ch for ch in class_name if ch.isdigit())
    return f"{level_code}-{number or class_name.upper()}".replace(" ", "-")
