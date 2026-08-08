"""Business logic services for the accounts application."""

from django.contrib.auth import get_user_model

User = get_user_model()

INITIAL_ROLES = [
    {"name": "Principal", "description": "Full system access and school administration."},
    {
        "name": "Assistant Principal",
        "description": "Limited administrative access to daily school operations.",
    },
    {
        "name": "Accountant",
        "description": "Manages billing, fee items, invoices, payments, and expenses.",
    },
]


def create_initial_roles() -> None:
    """Seed the initial system roles if they do not already exist."""
    from .models import Role

    for role_data in INITIAL_ROLES:
        Role.objects.get_or_create(name=role_data["name"], defaults=role_data)


def get_user_by_username_or_email(identifier: str):
    """Look up a user by username or email address."""
    try:
        return User.objects.get(username__iexact=identifier)
    except User.DoesNotExist:
        return User.objects.filter(email__iexact=identifier).first()
