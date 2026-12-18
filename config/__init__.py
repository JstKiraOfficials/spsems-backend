"""
config/__init__.py — Root package for the Django project configuration.

Imports the Celery application so that ``@shared_task`` decorators resolve to
the configured app no matter which module is imported first, and so the CLI
form ``celery -A config worker ...`` finds the app directly.

Contains the URL root, WSGI and ASGI entry points, the split settings package
(``config.settings``), and the Celery app (``config.celery``). No application
logic lives here.
"""

# Expose the Celery app at package level (import side effect is intentional).
from .celery import app as celery_app

__all__ = ("celery_app",)
