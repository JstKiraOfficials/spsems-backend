"""
config/wsgi.py — WSGI entry point for spsems-backend.

Exposes the WSGI callable as ``application`` for use by WSGI servers such as
gunicorn. Defaults to ``config.settings.production``; override by setting
``DJANGO_SETTINGS_MODULE`` in the deployment environment.

This file is excluded from test coverage because it is not invoked during
the test run.
"""

import os

from django.core.wsgi import get_wsgi_application

# Production is the safe default; local/staging deployments override this via
# the process environment before the WSGI server starts.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

application = get_wsgi_application()
