"""
conftest.py — Repository-root pytest fixtures.

Provides:
    - The tenant-context teardown contract every test relies on: after each
      test the tenant context is fully cleared so no test can leak an active
      institution or a lingering cross-tenant bypass.
    - Shared tenant fixtures (institution, other_institution, faculty,
      department, other_department) built on the institutions factories so
      domain tests start from consistent hierarchy rows.
    - ``in_tenant`` — a callable fixture scoping a block to a tenant.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import UUID

import pytest

from apps.core import tenancy


@pytest.fixture(autouse=True)
def _reset_tenant_context() -> Iterator[None]:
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


@pytest.fixture
def institution(db: Any) -> Any:
    """
    Provide the primary institution row used as the active tenant.

    Args:
        db: pytest-django database-access fixture dependency.

    Returns:
        A persisted Institution instance (status pending by default).
    """
    from apps.institutions.tests.factories import InstitutionFactory

    return InstitutionFactory()


@pytest.fixture
def other_institution(db: Any) -> Any:
    """
    Provide a second institution row for cross-tenant assertions.

    Args:
        db: pytest-django database-access fixture dependency.

    Returns:
        A persisted Institution distinct from the primary fixture.
    """
    from apps.institutions.tests.factories import InstitutionFactory

    return InstitutionFactory()


@pytest.fixture
def faculty(db: Any, institution: Any) -> Any:
    """
    Provide a faculty row inside the primary institution.

    Args:
        db: pytest-django database-access fixture dependency.
        institution: the primary tenant fixture.

    Returns:
        A persisted Faculty bound to the primary institution.
    """
    from apps.institutions.tests.factories import FacultyFactory

    return FacultyFactory(institution=institution)


@pytest.fixture
def department(db: Any, institution: Any, faculty: Any) -> Any:
    """
    Provide a department row in the primary faculty of the tenant.

    Args:
        db: pytest-django database-access fixture dependency.
        institution: the primary tenant fixture.
        faculty: the primary faculty fixture (same institution).

    Returns:
        A persisted Department bound to both hierarchy tiers.
    """
    from apps.institutions.tests.factories import DepartmentFactory

    return DepartmentFactory(institution=institution, faculty=faculty)


@pytest.fixture
def other_department(db: Any, institution: Any) -> Any:
    """
    Provide a second department under a second faculty of the same tenant.

    Args:
        db: pytest-django database-access fixture dependency.
        institution: the primary tenant fixture (reused deliberately).

    Returns:
        A persisted Department in a distinct same-institution faculty.
    """
    from apps.institutions.tests.factories import DepartmentFactory

    return DepartmentFactory(institution=institution)


@pytest.fixture
def in_tenant() -> Any:
    """
    Provide a context-manager factory scoping a block to one institution.

    Returns:
        A callable accepting an Institution (or its UUID) that yields a
        ``use_institution`` context manager for that tenant.
    """

    @contextmanager
    def _scope(target: Any) -> Iterator[None]:
        """
        Activate the target tenant for the duration of the block.

        Args:
            target: an Institution instance or its institution UUID.

        Yields:
            None; the previous tenant state is restored on exit.
        """
        tenant_id: UUID = target.id if hasattr(target, "id") else target
        with tenancy.use_institution(tenant_id):
            yield

    return _scope
