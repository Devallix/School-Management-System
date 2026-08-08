"""Clear the built-in default footer text so the footer uses the school name."""

from django.db import migrations

LEGACY_DEFAULT = "© Ebenezer Educational Centre 2026. All Rights Reserved."


def clear_legacy_footer(apps, schema_editor):
    SchoolProfile = apps.get_model("settings_app", "SchoolProfile")
    SchoolProfile.objects.filter(footer_text=LEGACY_DEFAULT).update(footer_text="")


class Migration(migrations.Migration):

    dependencies = [
        ("settings_app", "0002_alter_schoolprofile_footer_text"),
    ]

    operations = [
        migrations.RunPython(clear_legacy_footer, migrations.RunPython.noop),
    ]
