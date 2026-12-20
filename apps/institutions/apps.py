"""
apps/institutions/apps.py — Application configuration for the institutions app.

Declares the Django app (``apps.institutions``, label ``institutions``) that
owns the tenant hierarchy models and their migrations.
"""

from django.apps import AppConfig


class InstitutionsConfig(AppConfig):
    """
    Configuration for the institutions app.

    Attributes:
        name: full dotted package path used by Django's app registry.
        label: short registry label for table naming and cross-app references
            (matches the ``institutions.Institution`` / ``institutions.Department``
            settings strings consumed by ``apps.core``).
    """

    name = "apps.institutions"
    label = "institutions"
