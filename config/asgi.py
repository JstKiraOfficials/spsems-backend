"""
config/asgi.py — ASGI entry point for spsems-backend.

Exposes the ASGI callable as ``application`` for use by ASGI servers such as
uvicorn or Daphne. Defaults to ``config.settings.production``; override by
setting ``DJANGO_SETTINGS_MODULE`` in the deployment environment.

This file is excluded from test coverage because it is not invoked during
the test run.
"""

import os

from django.core.asgi import get_asgi_application

# Production is the safe default; deployments override this via the process
# environment.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")

application = get_asgi_application()
