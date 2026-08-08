from django.db import migrations


def seed_accountant_role(apps, schema_editor):
    """Create the Accountant role used to manage billing and fee items."""
    Role = apps.get_model("accounts", "Role")
    Role.objects.get_or_create(
        name="Accountant",
        defaults={
            "description": "Manages billing, fee items, invoices, payments, and expenses."
        },
    )


def remove_accountant_role(apps, schema_editor):
    """Remove the Accountant role (reverse operation)."""
    Role = apps.get_model("accounts", "Role")
    Role.objects.filter(name="Accountant").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0004_seed_full_access_roles"),
    ]

    operations = [
        migrations.RunPython(seed_accountant_role, remove_accountant_role),
    ]
