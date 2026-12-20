"""
apps/core/tests/test_health.py — Tests for the /healthz and /readyz endpoints.

``/healthz`` must always return 200 (no external dependencies).
``/readyz`` must return 200 when DB, cache Redis, and queue Redis are all
reachable, and 503 when any one of them raises.

External calls (database cursor, Redis ping) are monkeypatched to avoid
requiring live services during the test suite.
"""

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from django.test import RequestFactory


class TestHealthz:
    """Tests for the liveness probe endpoint."""

    def test_healthz_returns_200(self) -> None:
        """
        ``/healthz`` must return 200 with ``{"status": "ok"}`` unconditionally.

        Raises:
            AssertionError: on any deviation.
        """
        from apps.core.views import healthz

        factory = RequestFactory()
        request = factory.get("/healthz")
        response = healthz(request)
        assert response.status_code == 200
        import json

        body = json.loads(response.content)
        assert body == {"status": "ok"}


class TestReadyz:
    """Tests for the readiness probe endpoint."""

    def _make_request(self) -> Any:
        """Return a GET request aimed at /readyz."""
        factory = RequestFactory()
        return factory.get("/readyz")

    def test_readyz_returns_200_when_all_checks_pass(self) -> None:
        """
        When DB and both Redis instances are healthy, /readyz returns 200.

        Raises:
            AssertionError: on wrong status or body structure.
        """
        import json

        from apps.core.views import readyz

        mock_cursor = MagicMock()
        mock_cursor.__enter__ = MagicMock(return_value=mock_cursor)
        mock_cursor.__exit__ = MagicMock(return_value=False)
        mock_cursor.execute = MagicMock()

        mock_redis = MagicMock()
        mock_redis.ping = MagicMock(return_value=True)

        with (
            patch("apps.core.views.connection.cursor", return_value=mock_cursor),
            patch("apps.core.views.redis.Redis.from_url", return_value=mock_redis),
        ):
            response = readyz(self._make_request())

        assert response.status_code == 200
        body = json.loads(response.content)
        assert body["status"] == "ok"
        assert body["checks"]["database"] == "ok"
        assert body["checks"]["redis_cache"] == "ok"
        assert body["checks"]["redis_queue"] == "ok"

    @pytest.mark.parametrize(
        "fail_target",
        ["database", "redis_cache", "redis_queue"],
    )
    def test_readyz_returns_503_when_check_fails(self, fail_target: str) -> None:
        """
        /readyz returns 503 and marks the failing check as "error".

        Args:
            fail_target: which check to simulate failing.

        Raises:
            AssertionError: when the response code or body differs.
        """
        import json

        from apps.core.views import readyz

        mock_cursor = MagicMock()
        mock_cursor.__enter__ = MagicMock(return_value=mock_cursor)
        mock_cursor.__exit__ = MagicMock(return_value=False)

        # Track how many times Redis.from_url is called so we can fail
        # the correct instance (cache=first call, queue=second call).
        redis_call_count = 0

        def _redis_factory(url: str, **kwargs: Any) -> MagicMock:
            nonlocal redis_call_count
            redis_call_count += 1
            mock = MagicMock()
            if fail_target == "redis_cache" and redis_call_count == 1:
                mock.ping.side_effect = ConnectionError("cache down")
            elif fail_target == "redis_queue" and redis_call_count == 2:
                mock.ping.side_effect = ConnectionError("queue down")
            return mock

        if fail_target == "database":
            mock_cursor.execute = MagicMock(side_effect=Exception("db down"))
        else:
            mock_cursor.execute = MagicMock()

        with (
            patch("apps.core.views.connection.cursor", return_value=mock_cursor),
            patch("apps.core.views.redis.Redis.from_url", side_effect=_redis_factory),
        ):
            response = readyz(self._make_request())

        assert response.status_code == 503
        body = json.loads(response.content)
        assert body["status"] == "unavailable"
        assert body["checks"][fail_target] == "error"
