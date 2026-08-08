"""Alias module for backward compatibility.

The canonical permission helpers live in ``accounts.permissions``.
"""

from .permissions import permission_required, role_required  # noqa: F401
