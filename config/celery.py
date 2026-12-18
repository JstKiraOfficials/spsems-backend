"""
config/celery.py — Celery application instance for spsems-backend.

Creates the single Celery app named ``spsems``, configures it from Django
settings under the ``CELERY`` namespace, and enables task autodiscovery for
all installed apps.

Queue topology (six isolated queues) and reliability settings are defined in
``config/settings/base.py``; this module only wires the app to Django.

The task queues are: ``critical``, ``default``, ``notifications``, ``files``,
``reports``, and ``ml``. Workers are started with ``-Q`` listing all six in
``docker-compose.yml``.
"""

import os

from celery import Celery

# Default to local settings for ad-hoc CLI usage; deployments override this via
# the process environment before workers start.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

# Single Celery application for the whole backend.
app = Celery("spsems")

# Read all CELERY_* settings from Django settings (namespace="CELERY").
app.config_from_object("django.conf:settings", namespace="CELERY")

# Discover tasks.py / tasks/ modules inside every installed Django app.
app.autodiscover_tasks()
