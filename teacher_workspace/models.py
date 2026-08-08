from django.db import models

from teachers.models import Teacher


class TeacherWorkspace(Teacher):
    """Placeholder proxy that registers Teacher Workspace permissions.

    The workspace is a permission-gated feature rather than a data model.
    This proxy provides a Django content type so the ``view_teacher_workspace``
    permission can be assigned to roles from the role-management screens.
    """

    class Meta:
        proxy = True
        default_permissions = ()
        verbose_name = "Teacher Workspace"
        verbose_name_plural = "Teacher Workspaces"
        permissions = [
            ("view_teacher_workspace", "Can view the Teacher Workspace"),
        ]
