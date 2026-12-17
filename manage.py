#!/usr/bin/env python
"""
manage.py — Django management command entry point.

Sets the default settings module to ``config.settings.local`` for local
development. Override by setting the ``DJANGO_SETTINGS_MODULE`` environment
variable before running (e.g. ``DJANGO_SETTINGS_MODULE=config.settings.test``
for running the test suite).

Do NOT use this file to run production commands; use the WSGI/ASGI entry
point instead.
"""

import os
import sys


def main() -> None:
    """
    Execute a Django management command.

    Reads ``DJANGO_SETTINGS_MODULE`` from the environment (defaulting to
    ``config.settings.local``) and delegates to Django's execute mechanism.

    Raises:
        ImportError: If Django is not installed or cannot be found on the
            Python path.
    """
    # Default to local settings; production deployments override this via the
    # process environment before invoking gunicorn / manage.py.
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Could not import Django. Make sure it is installed and available "
            "on your PYTHONPATH, and that you have activated the virtual "
            "environment."
        ) from exc

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
