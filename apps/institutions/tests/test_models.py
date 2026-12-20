"""
apps/institutions/tests/test_models.py — Tenant isolation tests for the hierarchy.

Covers the concrete behaviours the Phase 06 abstract machinery promised:
fail-closed manager scoping, audited cross-tenant visibility, save-time
institution matching, faculty/institution consistency for departments,
Institution code immutability plus identifier validation, and Django admin
wiring for operator tooling.
"""

from typing import Any, cast

import pytest
from django.core.exceptions import ValidationError

from apps.core import tenancy
from apps.core.tenancy import TenantContextMissing, TenantMismatch
from apps.institutions.tests.factories import (
    DepartmentFactory,
    FacultyFactory,
    InstitutionFactory,
)

from ..models import Department, Faculty, Institution

pytestmark = pytest.mark.django_db


class TestTenantManagerScoping:
    """Fail-closed scoping on Faculty's tenant manager."""

    def test_tenant_manager_requires_context(self) -> None:
        """
        Querying Faculty without tenant context must raise TenantContextMissing.

        Raises:
            AssertionError: when the fail-closed contract is violated.
        """
        with pytest.raises(TenantContextMissing):
            list(Faculty.objects.all())

    def test_tenant_manager_filters_and_cross_tenant(
        self, institution: Any, other_institution: Any, faculty: Any
    ) -> None:
        """
        Active context filters rows; an audited bypass widens visibility.

        Args:
            institution: primary tenant fixture.
            other_institution: second tenant fixture.
            faculty: a row in the primary tenant (others created below).

        Raises:
            AssertionError: when scoping or bypass enumeration differs.
        """
        # Precondition: the supplied faculty row really belongs to the tenant.
        assert faculty.institution_id == institution.id

        # A faculty in the other tenant so visibility modes differ.
        FacultyFactory(institution=other_institution)

        with tenancy.use_institution(institution.id):
            scoped = list(Faculty.objects.all())
            assert all(row.institution_id == institution.id for row in scoped)
            assert len(scoped) >= 1

        with (
            tenancy.use_institution(institution.id),
            tenancy.cross_tenant("administrative listing"),
        ):
            visible_ids = {row.institution_id for row in Faculty.objects.all()}
            assert visible_ids == {institution.id, other_institution.id}


class TestTenantSaveGuards:
    """Save-time institution matching on tenant rows."""

    def test_tenant_model_rejects_mismatched_institution_on_save(
        self, institution: Any, other_institution: Any
    ) -> None:
        """
        Saving a Faculty for another institution under active context fails.

        Args:
            institution: primary tenant fixture (activated for the block).
            other_institution: tenant the row must NOT belong to.

        Raises:
            AssertionError: when TenantMismatch is not raised.
        """
        rogue = cast(Faculty, FacultyFactory(institution=other_institution, code="ROGUE01"))

        with tenancy.use_institution(institution.id):
            rogue.name = "Rogue Faculty"
            with pytest.raises(TenantMismatch):
                rogue.save()

    def test_new_row_inherits_active_institution(self, institution: Any) -> None:
        """
        A context-created Faculty adopts the active institution automatically.

        Args:
            institution: primary tenant fixture.

        Raises:
            AssertionError: when the institution is not auto-assigned.
        """
        faculty = Faculty()
        faculty.name = "Context Faculty"
        faculty.code = "CTXFAC1"

        with tenancy.use_institution(institution.id):
            faculty.save()
            assert faculty.institution_id == institution.id


class TestDepartmentFacultyConsistency:
    """Faculty/institution consistency for department rows."""

    def test_department_rejects_faculty_from_another_institution(
        self, institution: Any, other_institution: Any
    ) -> None:
        """
        Saving a Department pointing at another tenant's faculty is rejected.

        Args:
            institution: primary tenant fixture.
            other_institution: tenant whose faculty row is misused.

        Raises:
            AssertionError: when ValidationError is not raised.
        """
        foreign_faculty = cast(Faculty, FacultyFactory(institution=other_institution))

        with tenancy.use_institution(institution.id):
            department = Department(
                faculty=foreign_faculty,
                name="Bad Department",
                code="BADDEP1",
            )
            with pytest.raises(ValidationError):
                department.save()

    def test_department_accepts_same_institution_faculty(
        self, institution: Any, faculty: Any
    ) -> None:
        """
        A same-institution faculty reference saves cleanly in tenant context.

        Args:
            institution: primary tenant fixture.
            faculty: faculty row inside that tenant.

        Raises:
            AssertionError: when the valid save fails.
        """
        department = Department(faculty=faculty, name="Valid Department", code="VALDEP1")

        with tenancy.use_institution(institution.id):
            department.save()
            assert department.institution_id == institution.id


class TestInstitutionIdentityRules:
    """Immutability and identifier validation on the tenant root."""

    def test_institution_code_immutable_and_validated(self, institution: Any) -> None:
        """
        Changing code post-creation raises; invalid code/slug fail full_clean.

        Args:
            institution: persisted tenant root fixture.

        Raises:
            AssertionError: when immutability or validation is not enforced.
        """
        # Immutable identity: mutating a stored code must be refused.
        institution.code = "CHANGED1"
        with pytest.raises(ValueError):
            institution.save()

        # Fresh objects still validate identifiers strictly.
        bad_code: Institution = InstitutionFactory.build(code="lowercase")
        with pytest.raises(ValidationError):
            bad_code.full_clean(exclude={"slug"})

        bad_slug: Institution = InstitutionFactory.build(slug="Not-Lowercase")
        with pytest.raises(ValidationError):
            bad_slug.full_clean(exclude={"code"})


class TestAdminRegistrations:
    """Django admin wiring and operator-scope behaviour for the hierarchy."""

    def test_all_hierarchy_models_are_registered(self) -> None:
        """
        Institution, Faculty, and Department must be registered with the admin.

        Raises:
            AssertionError: when any hierarchy model is missing from the
                admin registry (BA rule: operator tooling availability).
        """
        from django.contrib import admin as django_admin

        # Registry introspection: private attr accessed read-only via getattr.
        registry: dict[type[Any], Any] = getattr(django_admin.site, "_registry", {})
        assert Institution in registry
        assert Faculty in registry
        assert Department in registry

    def test_admin_querysets_are_unscoped_for_operators(
        self,
        institution: Any,
        other_institution: Any,
        faculty: Any,
    ) -> None:
        """
        Admin listing querysets include rows across tenants under active context.

        Args:
            institution: primary tenant fixture.
            other_institution: second tenant fixture (faculty row added below).
            faculty: faculty row inside the primary tenant.

        Raises:
            AssertionError: when the admin queryset filters by tenant context.
        """
        from django.contrib import admin as django_admin

        from apps.institutions.admin import DepartmentAdmin, FacultyAdmin

        # Materialise cross-tenant rows so both tenant ids appear in listings.
        FacultyFactory(institution=other_institution)
        DepartmentFactory(institution=institution, faculty=faculty)

        faculty_admin = FacultyAdmin(Faculty, django_admin.site)
        department_admin = DepartmentAdmin(Department, django_admin.site)

        with tenancy.use_institution(institution.id):
            faculty_rows = list(faculty_admin.get_queryset(request=None))
            department_rows = list(department_admin.get_queryset(request=None))

        tenant_ids = {row.institution_id for row in faculty_rows}
        assert tenant_ids == {institution.id, other_institution.id}
        assert len(department_rows) >= 1


# Reference DepartmentFactory so factory imports remain complete for future
# department-focused suites in this module.
_ = DepartmentFactory
