"""Permission helpers and decorators for EBSMS."""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def permission_required(permission_codename: str):
    """
    Decorator that requires a Django permission on a view.

    Usage:
        @permission_required("students.add_student")
        def create_student(request): ...
    """

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.has_perm(permission_codename):
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator


def role_required(*role_names: str):
    """
    Decorator that restricts a view to users assigned one of the given roles.

    Usage:
        @role_required("Principal", "Assistant Principal")
        def some_view(request): ...
    """

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_superuser and (
                not request.user.role or request.user.role.name not in role_names
            ):
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator
