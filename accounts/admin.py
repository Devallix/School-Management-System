"""Admin registrations for the accounts application."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser, Role


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    """Admin interface for managing roles."""

    list_display = ("name", "description", "is_active", "created_at")
    search_fields = ("name", "description")
    list_filter = ("is_active",)
    filter_horizontal = ("permissions",)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """Admin interface for managing custom users."""

    list_display = ("username", "get_full_name", "email", "role", "is_active", "last_login")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = UserAdmin.fieldsets + (
        ("Profile", {"fields": ("phone_number", "profile_picture", "address", "role")}),
    )
