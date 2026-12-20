"""
config/urls.py — Root URL configuration for spsems-backend.

Mounts the Django admin site at the path defined by ``settings.ADMIN_URL``
(default ``ops-admin/``). Application API endpoints are added in later phases
under ``/api/v1/``.

Custom ``handler404`` and ``handler500`` return the standard JSON error
envelope (``code``, ``message``, ``details``, ``request_id``) instead of
HTML so non-DRF URL resolver misses are still machine-readable.

Using a non-default admin URL reduces automated discovery by scanners that
probe the well-known ``/admin/`` path.
"""

from django.conf import settings
from django.contrib import admin
from django.urls import path

urlpatterns = [
    # Admin site mounted at a configurable, non-default path for security.
    # ADMIN_URL is set via the DJANGO_ADMIN_URL env var (default: ops-admin/).
    path(settings.ADMIN_URL, admin.site.urls),
]

# Replace Django's default HTML error pages with JSON equivalents so every
# error response — DRF and non-DRF alike — uses the same machine-readable
# envelope with a request_id correlation field.
handler404 = "apps.core.views.handler404"
handler500 = "apps.core.views.handler500"
