"""
apps/core/apps.py — Application configuration for the core app.

Declares the Django app (``apps.core``, label ``core``) and applies the
django-stubs runtime genericity patch so typed managers and querysets used
throughout the project subscript correctly at runtime as well as under mypy.
"""

import django_stubs_ext
from django.apps import AppConfig


class CoreConfig(AppConfig):
    """
    Configuration for the core app.

    Attributes:
        name: full dotted package path used by Django's app registry.
        label: short registry label for table names and reverse accessors.
    """

    name = "apps.core"
    label = "core"

    def ready(self) -> None:
        """
        Apply runtime typing patches once the registry is initialised.

        Purpose:
            ``django_stubs_ext.monkeypatch`` adds ``__class_getitem__`` to
            Django manager/queryset classes so generic annotations such as
            ``models.Manager["TenantModel"]`` evaluate at runtime; mypy relies
            on the same generics statically.

        Returns:
            None; patches are applied in place.

        Raises:
            Nothing intentionally; patching is idempotent.
        """
        # Idempotent runtime patch for generic Django classes (typing only).
        django_stubs_ext.monkeypatch()
