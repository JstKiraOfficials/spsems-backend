"""
apps/core/views.py — Project-wide handler404 and handler500 views.

Django's ``handler404`` and ``handler500`` hooks in ``config/urls.py`` point
at these functions so non-DRF error pages (e.g. URL resolver misses) return
the same standard JSON envelope as DRF exceptions instead of HTML.

Security: stack traces are never included in 500 responses to clients.
"""

import logging

from django.http import HttpRequest, JsonResponse

from apps.core.logging import get_request_id

logger = logging.getLogger(__name__)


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
    # Log the event; the exception is already in the server log at this point.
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
