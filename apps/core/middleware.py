"""
apps/core/middleware.py — Request-ID correlation and tenant context middleware.

``RequestIDMiddleware`` (first in MIDDLEWARE):
    - Reads ``HTTP_X_REQUEST_ID`` from the inbound request and validates it
      against ``^[A-Za-z0-9-]{8,64}$``.  Valid headers are accepted as-is;
      invalid or absent headers produce a fresh ``uuid4().hex`` ID.
    - Stores the ID on ``request.request_id``, populates the logging context
      variable so every log record in the request carries the correlation ID,
      and adds ``X-Request-ID`` to the response.
    - Resets the logging context variable in a ``finally`` block so the ID
      never leaks into the next request on the same thread/task.

``TenantContextMiddleware`` (after AuthenticationMiddleware):
    - Clears any stale tenant context before the view runs.
    - Clears it again in ``finally`` so context never leaks across requests.
    - Tenant activation happens inside the base API view (``CoreViewMixin``)
      after authentication, not here.
"""

import re
import uuid
from collections.abc import Callable
from typing import Any

from django.http import HttpRequest, HttpResponse

from apps.core import tenancy
from apps.core.logging import reset_request_id, set_request_id

# Pattern for inbound X-Request-ID values we accept verbatim.
_VALID_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9\-]{8,64}$")


class RequestIDMiddleware:
    """
    Assign and propagate a request correlation ID for every HTTP request.

    Must be placed **first** in ``MIDDLEWARE`` so the ID is available to all
    downstream middleware and views.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """
        Store the next middleware/view callable.

        Args:
            get_response: the next layer in the middleware chain.
        """
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """
        Process the request: assign an ID, log it, attach it to the response.

        Args:
            request: the incoming HTTP request.

        Returns:
            The HTTP response from the next middleware/view, with
            ``X-Request-ID`` header appended.
        """
        inbound = request.META.get("HTTP_X_REQUEST_ID", "")
        # Accept only well-formed IDs to prevent header injection.
        if isinstance(inbound, str) and _VALID_REQUEST_ID_RE.match(inbound):
            request_id = inbound
        else:
            # Hex UUID has no dashes; always 32 chars — well inside the limit.
            request_id = uuid.uuid4().hex

        request.request_id = request_id  # type: ignore[attr-defined]
        token = set_request_id(request_id)
        try:
            response: HttpResponse = self.get_response(request)
        finally:
            # Always reset so the next request on this thread gets a clean ID.
            reset_request_id(token)

        response["X-Request-ID"] = request_id
        return response


class TenantContextMiddleware:
    """
    Clear tenant context before and after every HTTP request.

    Must be placed immediately after ``AuthenticationMiddleware`` so it runs
    after authentication but before the view. Actual tenant activation is
    deferred to ``CoreViewMixin.initial()`` where the authenticated user is
    already available.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """
        Store the next middleware/view callable.

        Args:
            get_response: the next layer in the middleware chain.
        """
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """
        Clear tenant context, dispatch the request, and clear again on exit.

        Args:
            request: the incoming HTTP request.

        Returns:
            The HTTP response from the next middleware/view.
        """
        # Clear any stale context from a previous request on the same thread.
        tenancy.deactivate()
        try:
            response: HttpResponse = self.get_response(request)
        finally:
            # Defence-in-depth: clear even if the view raised an exception.
            tenancy.deactivate()
        return response


def _dummy_get_response(request: Any) -> Any:  # pragma: no cover
    """Placeholder satisfying the middleware signature in module-level docs."""
    return None
