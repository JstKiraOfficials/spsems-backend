"""
config/settings/local.py — Local development settings for spsems-backend.

Imports all shared settings from ``config.settings.base`` and overrides only
the values that differ in a local developer environment:

- DEBUG is True.
- ALLOWED_HOSTS defaults to localhost / 127.0.0.1.
- Email is printed to the console instead of being sent.
- The DRF browsable API renderer is enabled for interactive exploration.

This module must never be used in staging or production.
"""

from .base import *  # noqa: F401, F403 — intentional star import for settings
from .base import REST_FRAMEWORK, env

# ---------------------------------------------------------------------------
# Debug
# ---------------------------------------------------------------------------

# Override DEBUG to True for local development; base defaults to False.
DEBUG = env.bool("DJANGO_DEBUG", default=True)

# Default to localhost for convenience; override via DJANGO_ALLOWED_HOSTS.
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------

# Print emails to the console in lieu of a real SMTP backend.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ---------------------------------------------------------------------------
# DRF — add browsable API renderer for local interactive use
# ---------------------------------------------------------------------------

# The base settings define only JSONRenderer; here we append the browsable
# renderer so developers can explore the API in a browser.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}
