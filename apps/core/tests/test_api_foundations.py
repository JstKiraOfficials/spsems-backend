"""
apps/core/tests/test_api_foundations.py — Tests for core API building blocks.

Covers:
    - Every error type mapping to the correct status code and JSON envelope.
    - Stack trace suppression for unhandled exceptions when DEBUG is False.
    - Request ID acceptance (valid inbound) and generation (invalid/absent).
    - DenyAll default permission returning 403.
    - Tenant context activation for authenticated users with institution_id.

These tests use Django's test client and inline URL/view definitions to avoid
coupling to domain apps that do not exist yet.
"""

import uuid
from typing import Any
from unittest.mock import MagicMock

import pytest
from django.http import Http404
from django.test import RequestFactory, override_settings
from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory

from apps.core import tenancy
from apps.core.api.exceptions import ConflictError, exception_handler
from apps.core.api.permissions import DenyAll
from apps.core.api.views import BaseAPIView, CoreViewMixin
from apps.core.logging import get_request_id
from apps.core.middleware import RequestIDMiddleware, TenantContextMiddleware
from apps.core.tenancy import TenantContextMissing, TenantMismatch

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ctx() -> dict[str, Any]:
    """
    Return a minimal exception-handler context dict.

    Returns:
        A dict with ``request`` and ``view`` keys set to ``None``; sufficient
        for handler tests that do not inspect the view.
    """
    return {"request": None, "view": None}


def _body(response: Response) -> dict[str, Any]:
    """
    Extract the response data as a plain dict.

    Args:
        response: a DRF Response object.

    Returns:
        The ``response.data`` dict cast to plain ``dict``.
    """
    return dict(response.data)


# ---------------------------------------------------------------------------
# Error format mapping
# ---------------------------------------------------------------------------


class TestErrorFormatMapping:
    """Every mapped exception type must produce the standard JSON envelope."""

    @pytest.mark.parametrize(
        ("exc", "expected_status", "expected_code"),
        [
            (ValidationError({"name": ["required"]}), 400, "validation_error"),
            (NotAuthenticated(), 401, "not_authenticated"),
            (AuthenticationFailed(), 401, "not_authenticated"),
            (PermissionDenied(), 403, "permission_denied"),
            (NotFound(), 404, "not_found"),
            (Http404(), 404, "not_found"),
            (MethodNotAllowed("POST"), 405, "method_not_allowed"),
            (ConflictError(), 409, "conflict"),
            (Throttled(), 429, "rate_limited"),
            (TenantContextMissing(), 500, "server_error"),
            (TenantMismatch(), 500, "server_error"),
        ],
    )
    def test_error_format_mapping(
        self, exc: Exception, expected_status: int, expected_code: str
    ) -> None:
        """
        Each exception maps to its documented status code and error code.

        Args:
            exc: the exception instance to handle.
            expected_status: the HTTP status code the response must carry.
            expected_code: the ``code`` field in the JSON envelope.

        Raises:
            AssertionError: on any mismatch.
        """
        with override_settings(DEBUG=False):
            response = exception_handler(exc, _ctx())
        assert response is not None
        assert response.status_code == expected_status
        body = _body(response)
        assert body["code"] == expected_code
        assert "message" in body
        assert "details" in body
        assert "request_id" in body

    def test_throttled_adds_retry_after_header(self) -> None:
        """
        Throttled responses must include a ``Retry-After`` header.

        Raises:
            AssertionError: when the header is absent.
        """
        exc = Throttled(wait=30.0)
        response = exception_handler(exc, _ctx())
        assert response is not None
        assert "Retry-After" in response

    def test_validation_error_puts_field_errors_in_details(self) -> None:
        """
        Field-level validation errors must appear inside ``details``.

        Raises:
            AssertionError: when field errors are not in ``details``.
        """
        exc = ValidationError({"email": ["Enter a valid email address."]})
        response = exception_handler(exc, _ctx())
        assert response is not None
        assert "email" in _body(response)["details"]


# ---------------------------------------------------------------------------
# Stack trace suppression
# ---------------------------------------------------------------------------


class TestUnhandledError:
    """Unhandled exceptions must not leak stack traces when DEBUG is False."""

    def test_hides_stack_trace_when_debug_false(self) -> None:
        """
        An unhandled RuntimeError returns 500 JSON without trace details.

        Raises:
            AssertionError: if the response is None, not 500, or leaks info.
        """
        with override_settings(DEBUG=False):
            response = exception_handler(RuntimeError("internal"), _ctx())
        assert response is not None
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        body = _body(response)
        assert body["code"] == "server_error"
        assert "internal" not in str(body)
        assert "traceback" not in str(body).lower()

    def test_debug_true_returns_none_for_unhandled(self) -> None:
        """
        In DEBUG mode unhandled exceptions delegate to DRF's default handler.

        Returns:
            Asserts ``None`` for a bare non-DRF exception type.
        """
        with override_settings(DEBUG=True):
            response = exception_handler(RuntimeError("debug"), _ctx())
        # DRF's default handler returns None for non-DRF exceptions.
        assert response is None


# ---------------------------------------------------------------------------
# Request ID middleware
# ---------------------------------------------------------------------------


class TestRequestIDMiddleware:
    """RequestIDMiddleware must accept valid IDs and generate new ones otherwise."""

    def _make_middleware(self) -> RequestIDMiddleware:
        """Return a middleware instance with a trivial pass-through response."""
        from django.http import HttpResponse

        def _get_response(request: Any) -> Any:
            return HttpResponse()

        return RequestIDMiddleware(_get_response)

    def test_valid_inbound_id_is_preserved(self) -> None:
        """
        A well-formed ``X-Request-ID`` must be echoed back unchanged.

        Raises:
            AssertionError: when the response ID differs from the inbound one.
        """
        middleware = self._make_middleware()
        factory = RequestFactory()
        request = factory.get("/", HTTP_X_REQUEST_ID="abc12345")
        response = middleware(request)
        assert response["X-Request-ID"] == "abc12345"
        assert request.request_id == "abc12345"  # type: ignore[attr-defined]

    @pytest.mark.parametrize("bad_id", ["", "short", "bad id!", "x" * 65])
    def test_invalid_inbound_id_is_replaced(self, bad_id: str) -> None:
        """
        Malformed or absent ``X-Request-ID`` values are replaced with a UUID hex.

        Args:
            bad_id: an ID string that should not be accepted.

        Raises:
            AssertionError: when the response carries the bad inbound value.
        """
        middleware = self._make_middleware()
        factory = RequestFactory()
        request = factory.get("/", HTTP_X_REQUEST_ID=bad_id)
        response = middleware(request)
        generated = response["X-Request-ID"]
        assert generated != bad_id
        # Generated ID is a 32-char hex string with no dashes.
        assert len(generated) == 32
        int(generated, 16)  # Raises ValueError if not hex.

    def test_missing_header_generates_id(self) -> None:
        """
        Requests without ``X-Request-ID`` receive a generated hex UUID.

        Raises:
            AssertionError: when no ID is set on the request or response.
        """
        middleware = self._make_middleware()
        factory = RequestFactory()
        request = factory.get("/")
        response = middleware(request)
        generated = response["X-Request-ID"]
        assert len(generated) == 32
        int(generated, 16)

    def test_context_var_reset_after_request(self) -> None:
        """
        The request-ID context variable must be cleared after the request.

        Raises:
            AssertionError: if the context var retains the request ID.
        """
        middleware = self._make_middleware()
        factory = RequestFactory()
        request = factory.get("/")
        middleware(request)
        # After the request the context var reverts to its default sentinel.
        assert get_request_id() == "-"


# ---------------------------------------------------------------------------
# DenyAll permission
# ---------------------------------------------------------------------------


class TestDenyAllPermission:
    """DenyAll must reject every request regardless of method or user."""

    def test_has_permission_always_returns_false(self) -> None:
        """
        ``has_permission`` returns False for any request/view combination.

        Raises:
            AssertionError: if any call returns True.
        """
        perm = DenyAll()
        assert perm.has_permission(MagicMock(), MagicMock()) is False

    def test_has_object_permission_always_returns_false(self) -> None:
        """
        ``has_object_permission`` returns False for any object.

        Raises:
            AssertionError: if any call returns True.
        """
        perm = DenyAll()
        assert perm.has_object_permission(MagicMock(), MagicMock(), object()) is False


# ---------------------------------------------------------------------------
# Tenant context activation
# ---------------------------------------------------------------------------


class TestTenantContextActivation:
    """BaseAPIView must activate tenant context for users with institution_id."""

    def test_authenticated_user_with_institution_activates_context(self) -> None:
        """
        CoreViewMixin.initial activates tenant context from request.user.

        Purpose:
            Exercises the mixin logic directly, bypassing DRF's Request
            wrapper (which replaces request.user during authentication); a
            full request-path integration test arrives with the real
            authentication backend in Phase 17.

        Raises:
            AssertionError: when the tenant context is not activated.
        """
        inst_id = uuid.uuid4()

        class _MockUser:
            is_authenticated = True
            institution_id = inst_id

        # Minimal sibling base so super().initial(...) inside the mixin
        # resolves to a real no-op instead of requiring the DRF pipeline.
        # Base order matters: CoreViewMixin must come FIRST so its initial()
        # is selected by the MRO; its super() then dispatches to _InitialBase.
        class _InitialBase:
            def initial(self, request: Any, *args: Any, **kwargs: Any) -> None:
                """No-op stand-in for DRF's initialisation phase."""

        class _ProbeView(CoreViewMixin, _InitialBase):
            """Composition used purely to invoke the mixin's initial()."""

        mock_request = MagicMock()
        mock_request.user = _MockUser()

        _ProbeView().initial(mock_request)

        assert tenancy.current_institution_id() == inst_id

    def test_anonymous_user_leaves_context_empty(self) -> None:
        """
        An anonymous request leaves the tenant context as None.

        Raises:
            AssertionError: if the context is non-None after the request.
        """
        from django.contrib.auth.models import AnonymousUser

        class _TestView(BaseAPIView):
            permission_classes = [AllowAny]

            def get(self, request: Any) -> Response:
                return Response({"ok": True})

        factory = APIRequestFactory()
        request = factory.get("/")
        request.user = AnonymousUser()
        view = _TestView.as_view()
        view(request)
        assert tenancy.current_institution_id() is None

    def test_tenant_middleware_clears_context_after_request(self) -> None:
        """
        TenantContextMiddleware leaves the context empty after every request.

        Raises:
            AssertionError: if the context is not None after the request.
        """
        from django.http import HttpResponse

        inst_id = uuid.uuid4()
        tenancy.activate(inst_id)

        def _get_response(request: Any) -> Any:
            return HttpResponse()

        middleware = TenantContextMiddleware(_get_response)
        factory = RequestFactory()
        request = factory.get("/")
        middleware(request)
        assert tenancy.current_institution_id() is None
