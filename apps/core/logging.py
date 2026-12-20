"""
apps/core/logging.py — Request-ID logging context and log filter.

Provides:
    - A ``contextvars.ContextVar`` that stores the current request ID string
      so every log record emitted during a request carries that ID without
      thread-safety concerns.
    - ``RequestIDFilter`` for the standard Python ``logging`` framework,
      attaching ``record.request_id`` from the context variable so the JSON
      formatter can include it in every structured log line.
    - Thin helpers ``set_request_id``, ``get_request_id``, and
      ``reset_request_id`` used by ``RequestIDMiddleware``.

No Django models, database access, or HTTP protocol logic lives here.
"""

import logging
from contextvars import ContextVar, Token

# Default sentinel when no request is active (e.g. management commands).
_REQUEST_ID_DEFAULT = "-"
_request_id_var: ContextVar[str] = ContextVar("request_id", default=_REQUEST_ID_DEFAULT)


def set_request_id(request_id: str) -> "Token[str]":
    """
    Store ``request_id`` in the context variable and return a reset token.

    Args:
        request_id: the correlation ID string for the current request.

    Returns:
        A ``Token`` that can restore the previous value via ``reset_request_id``.
    """
    return _request_id_var.set(request_id)


def get_request_id() -> str:
    """
    Return the correlation ID for the current context.

    Returns:
        The active request ID, or ``"-"`` when outside a request context.
    """
    return _request_id_var.get()


def reset_request_id(token: "Token[str]") -> None:
    """
    Restore the request-ID context to its value before ``set_request_id``.

    Args:
        token: the token returned by the matching ``set_request_id`` call.

    Returns:
        None.
    """
    _request_id_var.reset(token)


class RequestIDFilter(logging.Filter):
    """
    Log filter that injects the current request ID into every log record.

    Attach to any handler or logger to include ``request_id`` as a field in
    structured JSON output.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        """
        Attach ``record.request_id`` from the active context variable.

        Args:
            record: the log record being emitted.

        Returns:
            Always ``True`` — this filter never drops records; it only
            annotates them.
        """
        # Annotate unconditionally; the JSON formatter picks up the attribute.
        record.request_id = get_request_id()
        return True
