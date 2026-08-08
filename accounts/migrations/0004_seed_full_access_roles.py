# Generated manually. Initial seed of full-access permissions for the system
# roles now lives in accounts.signals.provision_system_role_permissions, a
# post_migrate receiver that runs after every permission row exists. This
# migration is kept as a no-op for a clean upgrade path from the original
# 0004_seed_full_access_roles.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0003_role_permissions"),
    ]

    operations = []
