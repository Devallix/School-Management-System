from django.db import migrations

SYSTEM_FULL_ACCESS_ROLES = ("Principal", "Assistant Principal")


def grant_workspace_permission(apps, schema_editor):
    """Grant the Teacher Workspace permission to seeded roles that already
    hold permissions.

    Fresh databases leave the seeded roles untouched: the ``post_migrate``
    provisioning signal grants every project permission (including this one)
    once the permission rows exist. Existing databases whose roles were seeded
    before this permission existed are patched here.
    """
    Role = apps.get_model("accounts", "Role")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")

    content_type, _ = ContentType.objects.get_or_create(
        app_label="teacher_workspace", model="teacherworkspace"
    )
    permission, _ = Permission.objects.get_or_create(
        content_type=content_type,
        codename="view_teacher_workspace",
        defaults={"name": "Can view the Teacher Workspace"},
    )
    for role in Role.objects.filter(name__in=SYSTEM_FULL_ACCESS_ROLES):
        if role.permissions.exists():
            role.permissions.add(permission)


def revoke_workspace_permission(apps, schema_editor):
    """Remove the Teacher Workspace permission from the seeded roles."""
    Role = apps.get_model("accounts", "Role")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")

    content_type = ContentType.objects.filter(
        app_label="teacher_workspace", model="teacherworkspace"
    ).first()
    if content_type is None:
        return
    permission = Permission.objects.filter(
        content_type=content_type, codename="view_teacher_workspace"
    ).first()
    if permission is None:
        return
    for role in Role.objects.filter(name__in=SYSTEM_FULL_ACCESS_ROLES):
        role.permissions.remove(permission)


class Migration(migrations.Migration):

    dependencies = [
        ("teacher_workspace", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(grant_workspace_permission, revoke_workspace_permission),
    ]
