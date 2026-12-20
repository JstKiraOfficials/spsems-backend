"""
apps/institutions/tests/factories.py — Factories for the tenant hierarchy.

Provides InstitutionFactory, FacultyFactory, and DepartmentFactory built on
the shared tenant-aware factory base from ``apps.core.tests.factories``.
Each factory supplies deterministic-format identifiers (uppercase codes,
lowercase slugs) so uniqueness constraints stay meaningful across tests.
"""

import factory

from apps.core.tests.factories import TenantDjangoModelFactory

from ..models import Department, Faculty, Institution


class InstitutionFactory(factory.django.DjangoModelFactory):
    """
    Factory for Institution rows (tenant roots, no bypass required).

    Attributes:
        Meta.model / django_get_or_create: bind the factory to Institution
            and make slug-based creation idempotent within a test.
    """

    class Meta:
        """Factory metadata."""

        model = Institution
        django_get_or_create = ("slug",)
        skip_postgeneration_save = True

    name = factory.Sequence(lambda n: f"Test University {n}")
    slug = factory.Sequence(lambda n: f"test-university-{n}")
    code = factory.Sequence(lambda n: f"INST{n:04d}")
    status = Institution.Status.PENDING
    faculty_label = "Faculty"
    contact_email = ""
    contact_phone = ""
    address = ""


class FacultyFactory(TenantDjangoModelFactory):
    """
    Factory for Faculty rows bound to an institution.

    Attributes:
        Meta.model: binds the factory to Faculty.
    """

    class Meta:
        """Factory metadata."""

        model = Faculty
        skip_postgeneration_save = True

    institution = factory.SubFactory(InstitutionFactory)
    name = factory.Sequence(lambda n: f"Faculty of Sciences {n}")
    code = factory.Sequence(lambda n: f"FAC{n:03d}")
    is_default = False


class DepartmentFactory(TenantDjangoModelFactory):
    """
    Factory for Department rows bound to an institution and faculty.

    Attributes:
        Meta.model: binds the factory to Department.
    """

    class Meta:
        """Factory metadata."""

        model = Department
        skip_postgeneration_save = True

    institution = factory.SubFactory(InstitutionFactory)
    faculty = factory.SubFactory(
        FacultyFactory,
        institution=factory.SelfAttribute("..institution"),
    )
    name = factory.Sequence(lambda n: f"Department of Computing {n}")
    code = factory.Sequence(lambda n: f"DEP{n:03d}")
