"""
apps/core/api/permissions.py — Default deny-all permission class.

The DenyAll permission is wired as ``DEFAULT_PERMISSION_CLASSES`` in
``REST_FRAMEWORK`` settings. Every view must therefore explicitly declare the
permissions it allows; failing to do so results in a 403 response rather than
accidentally open access.

This design enforces the principle of least privilege at the DRF layer:
no endpoint is reachable unless a developer actively chooses to open it.
"""

from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request


class DenyAll(BasePermission):
    """
    Reject every request unconditionally.

    Purpose:
        Default permission class that makes the entire API closed by default.
        Views that should be accessible must override ``permission_classes``
        explicitly.

    Returns:
        ``False`` for both ``has_permission`` and ``has_object_permission``
        regardless of the request, view, or object.
    """

    def has_permission(self, request: Request, view: Any) -> bool:
        """
        Deny all requests at the view level.

        Args:
            request: the incoming DRF request.
            view: the view being accessed.

        Returns:
            Always ``False``.
        """
        return False

    def has_object_permission(self, request: Request, view: Any, obj: object) -> bool:
        """
        Deny all requests at the object level.

        Args:
            request: the incoming DRF request.
            view: the view being accessed.
            obj: the object being accessed.

        Returns:
            Always ``False``.
        """
        return False
