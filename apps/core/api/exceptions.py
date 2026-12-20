"""
apps/core/api/exceptions.py — Standard exception handler and ConflictError.

Every API error response in spsems-backend has the same JSON envelope:

    {
        "code":       <machine-readable string>,
        "message":    <human-readable string>,
        "details":    <dict of field errors or empty dict>,
        "request_id": <correlation ID from the logging context var>
    }

The ``exception_handler`` here replaces DRF's default handler and is wired
through ``REST_FRAMEWORK["EXCEPTION_HANDLER"]`` in ``config/settings/base.py``.

Security note: stack traces are never serialised into the response when
``settings.DEBUG`` is ``False``; tenant context errors are logged at ERROR
before returning a generic 500 to the client.
"""

import logging
from typing import Any

from django.conf import settings
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_default_handler

from apps.core.logging import get_request_id
from apps.core.tenancy import TenantContextMissing, TenantMismatch

logger = logging.getLogger(__name__)


class ConflictError(APIException):
    """
    HTTP 409 Conflict.

    Raised when a request would create a resource that already exists or
    conflicts with existing state (e.g. duplicate matric number).
    """

    status_code = status.HTTP_409_CONFLICT
    default_detail = "Conflict."
    default_code = "conflict"


def _build_response(
    code: str,
    message: str,
    details: dict[str, Any],
    http_status: int,
    headers: dict[str, str] | None = None,
) -> Response:
    """
    Build a standard error ``Response`` with the core JSON envelope.

    Args:
        code: machine-readable error code string.
        message: human-readable error description.
        details: field-level errors or supplementary info (may be empty).
        http_status: the HTTP status code.
        headers: optional extra response headers (e.g. ``Retry-After``).

    Returns:
        A DRF ``Response`` ready to be returned from the exception handler.
    """
    body: dict[str, Any] = {
        "code": code,
        "message": message,
        "details": details,
        "request_id": get_request_id(),
    }
    response = Response(body, status=http_status)
    if headers:
        for key, value in headers.items():
            response[key] = value
    return response


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """
    Convert exceptions into the standard API error envelope.

    Handles all DRF and Django HTTP exceptions explicitly, then falls back to
    a generic 500 for unhandled exceptions (without stack traces when
    ``settings.DEBUG`` is ``False``).

    Args:
        exc: the exception raised by the view or DRF internals.
        context: dict containing ``"request"`` (DRF ``Request``) and
            ``"view"`` (the view instance).

    Returns:
        A ``Response`` with the standard JSON envelope, or ``None`` only when
        DRF's default handler returns ``None`` for a truly unknown exception
        type while ``DEBUG`` is ``True``.
    """
    # --- ValidationError (400) -------------------------------------------
    if isinstance(exc, ValidationError):
        raw = exc.detail
        if isinstance(raw, dict):
            # ValidationError keys may be int (list index) or str (field name);
            # coerce to str so the response dict is always JSON-serialisable.
            details: dict[str, Any] = {
                str(field): [str(e) for e in errs] for field, errs in raw.items()
            }
            message = "Validation failed."
        elif isinstance(raw, list):
            details = {"non_field_errors": [str(e) for e in raw]}
            message = str(raw[0]) if raw else "Validation failed."
        else:
            details = {}
            message = str(raw)
        return _build_response("validation_error", message, details, status.HTTP_400_BAD_REQUEST)

    # --- 401 ---------------------------------------------------------------
    if isinstance(exc, NotAuthenticated | AuthenticationFailed):
        return _build_response(
            "not_authenticated",
            str(exc.detail),
            {},
            status.HTTP_401_UNAUTHORIZED,
        )

    # --- PermissionDenied (403) -------------------------------------------
    if isinstance(exc, PermissionDenied):
        code = getattr(exc, "default_code", None)
        if hasattr(exc, "detail") and hasattr(exc.detail, "code"):
            code = exc.detail.code or code
        return _build_response(
            code or "permission_denied",
            str(exc.detail),
            {},
            status.HTTP_403_FORBIDDEN,
        )

    # --- Http404 / NotFound (404) ----------------------------------------
    if isinstance(exc, NotFound | Http404):
        detail = getattr(exc, "detail", "Not found.")
        return _build_response("not_found", str(detail), {}, status.HTTP_404_NOT_FOUND)

    # --- MethodNotAllowed (405) ------------------------------------------
    if isinstance(exc, MethodNotAllowed):
        return _build_response(
            "method_not_allowed",
            str(exc.detail),
            {},
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    # --- ConflictError (409) ---------------------------------------------
    if isinstance(exc, ConflictError):
        raw_code = exc.get_codes()
        code_str = raw_code if isinstance(raw_code, str) else "conflict"
        return _build_response(code_str, str(exc.detail), {}, status.HTTP_409_CONFLICT)

    # --- Throttled (429) -------------------------------------------------
    if isinstance(exc, Throttled):
        headers: dict[str, str] = {}
        # Throttled.wait is documented but absent from DRF stubs; use getattr.
        wait_value = getattr(exc, "wait", None)
        if wait_value is not None:
            headers["Retry-After"] = str(int(wait_value))
        return _build_response(
            "rate_limited",
            str(exc.detail),
            {},
            status.HTTP_429_TOO_MANY_REQUESTS,
            headers=headers,
        )

    # --- Tenant isolation violations (500) --------------------------------
    if isinstance(exc, TenantContextMissing | TenantMismatch):
        logger.error(
            "tenant_isolation_violation type=%s request_id=%s",
            type(exc).__name__,
            get_request_id(),
            exc_info=True,
        )
        return _build_response(
            "server_error",
            "An unexpected error occurred.",
            {},
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # --- Unhandled exceptions (500 when DEBUG is off) ---------------------
    if not settings.DEBUG:
        logger.error(
            "unhandled_exception type=%s request_id=%s",
            type(exc).__name__,
            get_request_id(),
            exc_info=True,
        )
        return _build_response(
            "server_error",
            "An unexpected error occurred.",
            {},
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # In DEBUG mode delegate to DRF's default handler (shows browsable error).
    return drf_default_handler(exc, context)
