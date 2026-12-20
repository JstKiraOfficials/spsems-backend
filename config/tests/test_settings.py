"""
config/tests/test_settings.py — Unit tests for spsems-backend settings modules.

Verifies critical settings values without starting a Django application server
or database connection. Each test imports the target settings module directly
and asserts the value.

These tests guard against accidental regressions such as removing Argon2 from
the hasher list or weakening the minimum password length.
"""

import os
import types
from typing import Any, cast

import pytest


def _load_production_settings() -> types.ModuleType:
    """
    Load ``config.settings.production`` with the minimum required env vars.

    Returns:
        The production settings module after environment variables are set.

    Notes:
        - Sets dummy env vars in ``os.environ`` before the import so that
          ``django-environ`` finds them.
        - Restores the original environment after the import to avoid
          polluting other tests.
        - The secret key value is intentionally a dummy — this function is
          used only in tests.
    """
    # Store any pre-existing values so we can restore them afterwards.
    _prev = {
        "DJANGO_SECRET_KEY": os.environ.get("DJANGO_SECRET_KEY"),
        "DATABASE_URL": os.environ.get("DATABASE_URL"),
        "REDIS_CACHE_URL": os.environ.get("REDIS_CACHE_URL"),
        "DJANGO_ALLOWED_HOSTS": os.environ.get("DJANGO_ALLOWED_HOSTS"),
        "DJANGO_SETTINGS_MODULE": os.environ.get("DJANGO_SETTINGS_MODULE"),
    }

    # Inject the minimum required env vars for production settings to load.
    os.environ["DJANGO_SECRET_KEY"] = "test-production-secret-key-at-least-50-chars-spsems-12345"
    os.environ["DATABASE_URL"] = "postgres://u:p@localhost:5432/db"
    os.environ["REDIS_CACHE_URL"] = "redis://localhost:6379/0"
    os.environ["DJANGO_ALLOWED_HOSTS"] = "api.example.com"
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.production"

    try:
        import importlib

        import config.settings.production as prod

        # Force a fresh reload in case a previous test already imported it.
        importlib.reload(prod)
        return prod
    finally:
        # Restore previous environment state.
        for key, value in _prev.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class TestPasswordHashers:
    """Tests for the password hasher configuration in base settings."""

    def test_argon2_is_primary_hasher(self) -> None:
        """
        Argon2PasswordHasher must be the first entry in PASSWORD_HASHERS.

        Purpose: ensures the application uses the memory-hard Argon2 algorithm
        for new password hashes (BA rule: password security policy).

        Raises:
            AssertionError: if Argon2PasswordHasher is not first.
        """
        # Import base settings directly (env vars already set by test.py
        # which is the active settings module during pytest).
        import config.settings.base as base

        assert base.PASSWORD_HASHERS[0] == ("django.contrib.auth.hashers.Argon2PasswordHasher"), (
            "Argon2PasswordHasher must be the primary password hasher. "
            f"Got: {base.PASSWORD_HASHERS[0]}"
        )


class TestPasswordValidators:
    """Tests for the password validator configuration in base settings."""

    def test_password_minimum_length_is_10(self) -> None:
        """
        MinimumLengthValidator must require at least 10 characters.

        Purpose: guards against reducing the minimum password length below the
        policy minimum (BA rule: password policy).

        Raises:
            AssertionError: if MinimumLengthValidator is absent or its
                min_length option is not 10.
        """
        import config.settings.base as base

        # Settings lists heterogeneous validator dicts; narrow them to typed
        # mappings so subscript access satisfies strict static checks.
        validators = cast("list[dict[str, Any]]", base.AUTH_PASSWORD_VALIDATORS)

        # Find the MinimumLengthValidator entry in the validators list.
        minimum_length_validator = next(
            (v for v in validators if "MinimumLengthValidator" in v["NAME"]),
            None,
        )

        assert (
            minimum_length_validator is not None
        ), "MinimumLengthValidator must be present in AUTH_PASSWORD_VALIDATORS."

        actual_min_length = minimum_length_validator.get("OPTIONS", {}).get("min_length")
        assert (
            actual_min_length == 10
        ), f"MinimumLengthValidator min_length must be 10, got: {actual_min_length}"


@pytest.fixture(scope="session")
def prod() -> types.ModuleType:
    """
    Load the production settings module with dummy env vars.

    Returns:
        The reloaded production settings module.
    """
    return _load_production_settings()


class TestProductionSecurityFlags:
    """Tests for security-critical settings in the production module."""

    def test_debug_is_false(self, prod: types.ModuleType) -> None:
        """
        DEBUG must be False in production.

        Purpose: prevents Django debug mode from being enabled in production,
        which would expose stack traces and internal state.

        Args:
            prod: the production settings module fixture.

        Raises:
            AssertionError: if DEBUG is True.
        """
        assert prod.DEBUG is False, "DEBUG must be False in production settings."

    def test_hsts_seconds_is_one_year(self, prod: types.ModuleType) -> None:
        """
        SECURE_HSTS_SECONDS must be 31 536 000 (365 days) in production.

        Purpose: ensures HSTS is configured for the full 1-year period required
        for effective HSTS enforcement.

        Args:
            prod: the production settings module fixture.

        Raises:
            AssertionError: if the value differs from 31 536 000.
        """
        assert (
            prod.SECURE_HSTS_SECONDS == 31536000
        ), f"SECURE_HSTS_SECONDS must be 31536000, got: {prod.SECURE_HSTS_SECONDS}"

    def test_session_cookie_secure(self, prod: types.ModuleType) -> None:
        """
        SESSION_COOKIE_SECURE must be True in production.

        Purpose: ensures session cookies are only transmitted over HTTPS.

        Args:
            prod: the production settings module fixture.

        Raises:
            AssertionError: if the value is not True.
        """
        assert (
            prod.SESSION_COOKIE_SECURE is True
        ), "SESSION_COOKIE_SECURE must be True in production settings."

    def test_csrf_cookie_secure(self, prod: types.ModuleType) -> None:
        """
        CSRF_COOKIE_SECURE must be True in production.

        Purpose: ensures CSRF tokens are only transmitted over HTTPS.

        Args:
            prod: the production settings module fixture.

        Raises:
            AssertionError: if the value is not True.
        """
        assert (
            prod.CSRF_COOKIE_SECURE is True
        ), "CSRF_COOKIE_SECURE must be True in production settings."

    def test_ssl_redirect_is_enabled(self, prod: types.ModuleType) -> None:
        """
        SECURE_SSL_REDIRECT must be True in production.

        Purpose: ensures all HTTP requests are redirected to HTTPS at the
        Django layer, providing a defence-in-depth fallback if the proxy
        fails to redirect.

        Args:
            prod: the production settings module fixture.

        Raises:
            AssertionError: if the value is not True.
        """
        assert (
            prod.SECURE_SSL_REDIRECT is True
        ), "SECURE_SSL_REDIRECT must be True in production settings."
