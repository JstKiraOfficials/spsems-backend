"""
apps/core/views.py — Operational health views and JSON error handlers.

Provides:
    - ``healthz``: liveness probe (no auth, no DB) at ``/healthz``.
    - ``readyz``: readiness probe (DB + cache Redis + queue Redis) at
      ``/readyz``; returns 503 when any dependency is unreachable.
    - ``handler404`` / ``handler500``: JSON replacements for Django's HTML
      error pages, using the standard core envelope with ``request_id``.

Security: stack traces are never included in 500 responses to clients.
No authentication is required for ``/healthz`` or ``/readyz``; these
endpoints are intended for load-balancer health probes and should not
be blocked by firewalls on the loopback or internal network.
"""

import logging
import os

import redis
from django.db import connection
from django.http import HttpRequest, JsonResponse

from apps.core.logging import get_request_id

logger = logging.getLogger(__name__)


def healthz(request: HttpRequest) -> JsonResponse:
    """
    Liveness probe: confirms the application process is alive.

    Does not check any external dependency. Used by load balancers and
    container orchestrators to decide whether to restart the process.

    Args:
        request: the incoming HTTP request (any method accepted).

    Returns:
        A 200 JSON response ``{"status": "ok"}``.
    """
    return JsonResponse({"status": "ok"})


def readyz(request: HttpRequest) -> JsonResponse:
    """
    Readiness probe: confirms every critical dependency is reachable.

    Checks:
        - PostgreSQL: ``SELECT 1`` via Django's database connection.
        - cache Redis: ``PING`` via ``redis-py`` with a 1-second timeout.
        - queue Redis: ``PING`` via ``redis-py`` with a 1-second timeout.

    Returns 200 when all checks pass; 503 when one or more fail.

    Args:
        request: the incoming HTTP request (any method accepted).

    Returns:
        A 200 or 503 JSON response with the structure::

            {
                "status": "ok" | "unavailable",
                "checks": {
                    "database": "ok" | "error",
                    "redis_cache": "ok" | "error",
                    "redis_queue": "ok" | "error"
                }
            }
    """
    checks: dict[str, str] = {}

    # --- PostgreSQL check -------------------------------------------------
    # SELECT 1 is the only raw SQL permitted in this module (spec rule).
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        checks["database"] = "ok"
    except Exception:
        logger.warning("readyz database check failed", exc_info=True)
        checks["database"] = "error"

    # --- Cache Redis check -----------------------------------------------
    try:
        redis.Redis.from_url(
            os.environ.get("REDIS_CACHE_URL", "redis://localhost:6379/0"),
            socket_connect_timeout=1,
            socket_timeout=1,
        ).ping()
        checks["redis_cache"] = "ok"
    except Exception:
        logger.warning("readyz redis_cache check failed", exc_info=True)
        checks["redis_cache"] = "error"

    # --- Queue Redis check -----------------------------------------------
    try:
        redis.Redis.from_url(
            os.environ.get("REDIS_QUEUE_URL", "redis://localhost:6380/0"),
            socket_connect_timeout=1,
            socket_timeout=1,
        ).ping()
        checks["redis_queue"] = "ok"
    except Exception:
        logger.warning("readyz redis_queue check failed", exc_info=True)
        checks["redis_queue"] = "error"

    all_ok = all(v == "ok" for v in checks.values())
    http_status = 200 if all_ok else 503
    return JsonResponse(
        {"status": "ok" if all_ok else "unavailable", "checks": checks},
        status=http_status,
    )


def handler404(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    """
    Return a JSON 404 response matching the standard error envelope.

    Args:
        request: the HTTP request that produced the 404.
        exception: the resolver exception, if any.

    Returns:
        A ``JsonResponse`` with status 404 and the standard error shape.
    """
    return JsonResponse(
        {
            "code": "not_found",
            "message": "The requested resource was not found.",
            "details": {},
            "request_id": get_request_id(),
        },
        status=404,
    )


def handler500(request: HttpRequest) -> JsonResponse:
    """
    Return a JSON 500 response matching the standard error envelope.

    Args:
        request: the HTTP request that caused the server error.

    Returns:
        A ``JsonResponse`` with status 500. No stack trace is included.
    """
    logger.error("server_error_handler500 request_id=%s", get_request_id())
    return JsonResponse(
        {
            "code": "server_error",
            "message": "An unexpected error occurred.",
            "details": {},
            "request_id": get_request_id(),
        },
        status=500,
    )
