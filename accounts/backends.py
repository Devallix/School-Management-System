"""Authentication backends for EBSMS."""

from django.contrib.auth.backends import ModelBackend


class RoleBackend(ModelBackend):
    """``ModelBackend`` that also grants permissions assigned via user roles.

    ``CustomUser.role`` carries a dynamic set of Django permissions. The stock
    backend only consults the built-in ``groups`` relation, so without this
    backend role permissions would never reach ``has_perm()`` or the ``perms``
    template variable.
    """

    def get_group_permissions(self, user_obj, obj=None):
        perms = super().get_group_permissions(user_obj, obj)
        if obj is None and getattr(user_obj, "role_id", None):
            role_perms = user_obj.role.permissions.values_list(
                "content_type__app_label", "codename"
            )
            perms.update(f"{app_label}.{codename}" for app_label, codename in role_perms)
        return perms
