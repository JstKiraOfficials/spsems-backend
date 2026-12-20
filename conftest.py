"""
conftest.py — Repository-root pytest fixtures.

Provides the tenant-context teardown contract every test relies on: after
each test the tenant context is fully cleared so no test can leak an active
institution or a lingering cross-tenant bypass into later tests.
"""

import pytest

from apps.core import tenancy


@pytest.fixture(autouse=True)
def _reset_tenant_context() -> None:
    """
    Clear tenant context after every test.

    Purpose:
        Guarantees isolation of the contextvars-based tenant state between
        tests regardless of assertion outcomes or failures (BA rule: tenant
        isolation in tests).

    Yields:
        None; teardown runs after the test body completes.
    """
    yield
    # Full reset covers both the institution id and any cross-tenant depth.
    tenancy.deactivate()
