"""Models for the accounts application: Role and CustomUser."""

from django.contrib.auth.models import AbstractUser, Permission
from django.db import models

from core.models import BaseModel


class Role(BaseModel):
    """A dynamic user role within the school management system."""

    name = models.CharField(max_length=100, unique=True, verbose_name="Role Name")
    description = models.TextField(blank=True, verbose_name="Description")
    permissions = models.ManyToManyField(
        Permission,
        blank=True,
        related_name="roles",
        verbose_name="Permissions",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Role"
        verbose_name_plural = "Roles"

    def __str__(self) -> str:
        return self.name


class CustomUser(AbstractUser):
    """Custom user model for the Ebenezer Educational Centre Management System."""

    phone_number = models.CharField(max_length=20, blank=True, verbose_name="Phone Number")
    profile_picture = models.ImageField(
        upload_to="users/profile/", blank=True, null=True, verbose_name="Profile Picture"
    )
    address = models.CharField(max_length=255, blank=True, verbose_name="Address")
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
        verbose_name="Role",
    )

    class Meta:
        ordering = ["first_name", "last_name"]
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self) -> str:
        return self.get_full_name() or self.username

    @property
    def display_role(self) -> str:
        """Return the user's role name, falling back to staff/group info."""
        if self.role:
            return self.role.name
        if self.is_superuser:
            return "Administrator"
        return "User"

    def get_group_permissions(self, obj=None):
        """Merge permissions granted through the user's role into the check."""
        perms = super().get_group_permissions(obj)
        if self.role_id:
            role_perms = self.role.permissions.values_list(
                "content_type__app_label", "codename"
            ).order_by()
            perms.update(f"{app_label}.{codename}" for app_label, codename in role_perms)
        return perms
