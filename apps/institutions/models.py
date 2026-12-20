"""
apps/institutions/models.py — The three-level tenant hierarchy.

Models:
    Institution — the tenant root (inherits BaseModel, NOT TenantModel).
    Faculty      — a tenant child of Institution (inherits TenantModel).
    Department   — a tenant child of Institution, grouped under a Faculty
                  (inherits TenantModel; carries the same-institution
                  faculty invariant).

Invariants (BA rules: tenant isolation, identifier hygiene):
    - Institution.code is immutable after creation; username composites
      embed it, so a silent change would orphan every account reference.
    - Faculty and Department rows are tenant-scoped: their default manager
      filters by the active institution and their saves reject mismatches.
    - Department rows may only reference a Faculty of the same Institution.
"""

from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from apps.core import tenancy
from apps.core.models import BaseModel, TenantModel
from apps.core.tenancy import TenantMismatch


class Institution(BaseModel):
    """
    The tenant root: one deploying academic organisation.

    Attributes:
        Status: lifecycle choices (pending → active, or suspended).
        name: display name of the organisation.
        slug: URL-safe lowercase identifier, unique across the platform.
        code: short uppercase unique code; immutable after creation.
        status: lifecycle state used to gate activation flows.
        faculty_label: configurable label shown for the faculty tier
            (``Faculty`` / ``School`` / ``College`` — decisions-log row 2).
        contact_email / contact_phone / address: operator contact details.
    """

    class Status(models.TextChoices):
        """Lifecycle states for an institution record."""

        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"

    name = models.CharField(max_length=200)
    slug = models.SlugField(
        max_length=50,
        unique=True,
        validators=[RegexValidator(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")],
        help_text="Lowercase, hyphen-separated; validated strictly lowercase.",
    )
    code = models.CharField(
        max_length=16,
        unique=True,
        validators=[RegexValidator(r"^[A-Z0-9]{2,16}$")],
        help_text="Immutable uppercase code embedded in composite usernames.",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    faculty_label = models.CharField(max_length=30, default="Faculty")
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)

    class Meta:
        """Table metadata and admin-facing naming."""

        verbose_name = "Institution"
        verbose_name_plural = "Institutions"
        ordering = ["name"]

    def __str__(self) -> str:
        """
        Return the human-readable identity used across logs and admin.

        Returns:
            The institution name (slug kept for URLs only).
        """
        return str(self.name)

    def save(self, *args: Any, **kwargs: Any) -> None:
        """
        Persist the institution while enforcing code immutability.

        Purpose:
            Composite usernames embed ``code``; mutating it after creation
            would silently orphan account references, so a stored-row code
            change is rejected outright.

        Args:
            *args/**kwargs: forwarded to Django's ``Model.save``.

        Raises:
            ValueError: when an existing row's ``code`` differs from the
                stored database value.
        """
        if not self._state.adding:
            stored = (
                type(self)._base_manager.filter(pk=self.pk).values_list("code", flat=True).first()
            )
            # Security check: identity-bearing code must never silently change.
            if stored is not None and stored != self.code:
                raise ValueError("Institution.code is immutable after creation.")
        # Keep slugs strictly lowercase regardless of caller input.
        self.slug = self.slug.strip().lower()
        super().save(*args, **kwargs)


class Faculty(TenantModel):
    """
    A faculty (or school/college) belonging to exactly one institution.

    Attributes:
        name: display name, unique within the institution.
        code: short uppercase code, unique within the institution.
        is_default: marks the hidden default faculty created when an
            institution does not use the faculty tier (row 2); uniqueness
            enforcement is deferred to Phase 37 by design.
    """

    name = models.CharField(max_length=200)
    code = models.CharField(
        max_length=10,
        validators=[RegexValidator(r"^[A-Z0-9]{1,10}$")],
    )
    is_default = models.BooleanField(default=False)

    class Meta:
        """Table metadata plus institution-scoped uniqueness."""

        verbose_name = "Faculty"
        verbose_name_plural = "Faculties"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "code"],
                name="uniq_faculty_institution_code",
            ),
            models.UniqueConstraint(
                fields=["institution", "name"],
                name="uniq_faculty_institution_name",
            ),
        ]

    def __str__(self) -> str:
        """
        Return the faculty's display name.

        Returns:
            The ``name`` value.
        """
        return str(self.name)


class Department(TenantModel):
    """
    An academic department inside one institution, grouped under a faculty.

    Attributes:
        faculty: protected FK to the Faculty tier (never cascaded away).
        name: display name.
        code: short uppercase code unique within the institution.
    """

    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.PROTECT,
        related_name="departments",
    )
    name = models.CharField(max_length=200)
    code = models.CharField(
        max_length=10,
        validators=[RegexValidator(r"^[A-Z0-9]{1,10}$")],
    )

    class Meta:
        """Table metadata plus institution-scoped uniqueness."""

        verbose_name = "Department"
        verbose_name_plural = "Departments"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["institution", "code"],
                name="uniq_department_institution_code",
            ),
        ]

    def __str__(self) -> str:
        """
        Return the department's display name.

        Returns:
            The ``name`` value.
        """
        return str(self.name)

    def save(self, *args: Any, **kwargs: Any) -> None:
        """
        Persist the department after proving faculty/institution consistency.

        Purpose:
            A department row may only reference a faculty of its own
            institution; otherwise tenant boundaries blur across tiers.

        Args:
            *args/**kwargs: forwarded to Django's ``Model.save`` (the
                TenantModel base still enforces the institution checks).

        Raises:
            ValidationError: when the referenced faculty belongs to another
                institution (surfaced for API-friendly handling) — wrapped
                around the core TenantMismatch signal.
            TenantMismatch / TenantContextMissing: propagated from the
                TenantModel base when institution context is absent or
                mismatched.
        """
        # TenantModel.save assigns the active institution only when it runs,
        # so derive the expected tenant now: an explicit row institution when
        # present, else the active context (None only under cross-tenant
        # creation, where this referential check is skipped deliberately).
        expected_institution = (
            self.institution_id
            if self.institution_id is not None
            else tenancy.current_institution_id()
        )
        if expected_institution is not None:
            # Read the faculty through the unscoped base manager: this is a
            # referential-integrity check, not tenant row access.
            faculty = Faculty._base_manager.filter(pk=self.faculty_id).first()
            if faculty is None or faculty.institution_id != expected_institution:
                raise ValidationError(
                    {"faculty": ("Department faculty must belong to the same institution.")}
                ) from TenantMismatch("cross-institution faculty reference")
        super().save(*args, **kwargs)
