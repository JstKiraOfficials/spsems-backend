"""
apps/core/models.py — Abstract base models with tenant isolation.

Defines the model hierarchy every concrete domain model inherits from:

    BaseModel               — UUID primary key and audit timestamps.
    TenantModel             — institution FK plus tenant-scoped manager/save.
    DepartmentScopedModel    — department FK with institution-consistency save.

Isolation invariants (BA rules: tenant isolation, defence in depth):
    - ``TenantManager.get_queryset`` filters rows to the active institution
      unless an explicit ``cross_tenant`` block is open; missing context
      raises ``TenantContextMissing`` instead of silently returning all rows.
    - ``TenantModel.save`` assigns the active institution to new rows and
      refuses to persist rows belonging to a different institution.
    - ``DepartmentScopedModel.save`` additionally proves the referenced
      department belongs to the same institution by reading the department
      model through ``apps.get_model``/``_base_manager`` — never by importing
      the institutions app (decisions-log row 10).

All models are abstract: no migrations are produced by this module.
"""

import uuid
from typing import Any

from django.apps import apps
from django.conf import settings
from django.db import models

from . import tenancy


class BaseModel(models.Model):
    """
    Abstract root model with a UUID primary key and audit timestamps.

    Fields:
        id: UUID primary key generated per row (no sequential id leakage).
        created_at: row creation timestamp, indexed for audit ordering.
        updated_at: last modification timestamp.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Mark the model abstract; no table is created for it."""

        abstract = True


class TenantManager(models.Manager["TenantModel"]):
    """
    Manager returning only rows belonging to the active institution.

    Behaviour:
        - Inside a ``cross_tenant`` block the queryset is returned unfiltered
          (explicit, audited bypass).
        - Without tenant context a ``TenantContextMissing`` error is raised:
          silence must fail closed rather than leak cross-tenant rows.
    """

    def get_queryset(self) -> models.QuerySet[Any]:
        """
        Build the tenant-scoped default queryset.

        Returns:
            A queryset filtered to ``institution_id`` equal to the active
            institution, or an unfiltered queryset inside a cross-tenant
            block.

        Raises:
            TenantContextMissing: when no institution context is active
                outside a cross-tenant block.
        """
        # Explicit audited bypass wins over scoping.
        if tenancy.is_cross_tenant():
            return super().get_queryset()

        institution_id = tenancy.current_institution_id()
        if institution_id is None:
            # Fail closed: absent context must never widen visibility.
            raise tenancy.TenantContextMissing(
                "Tenant-scoped query attempted without an active institution."
            )
        return super().get_queryset().filter(institution_id=institution_id)


class TenantModel(BaseModel):
    """
    Abstract model bound to exactly one institution.

    Attributes:
        institution: protected FK to the institution model named by the
            ``SPSEMS_INSTITUTION_MODEL`` settings string; ``related_name="+"``
            keeps the reverse side intentionally unreachable.
        objects: the tenant-scoped manager.
    """

    institution = models.ForeignKey(
        settings.SPSEMS_INSTITUTION_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
    )
    # Explicit annotation satisfies mypy and django-stubs for attribute access
    # on abstract models where the FK id column is not statically resolved.
    institution_id: uuid.UUID | None
    objects = TenantManager()

    class Meta:
        """Mark the model abstract; concrete apps subclass it."""

        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        """
        Persist the row while enforcing tenant ownership invariants.

        Purpose:
            New rows inherit the active institution; existing rows must match
            the active institution. Cross-tenant blocks skip the check.

        Args:
            *args/**kwargs: forwarded to Django's ``Model.save``.

        Raises:
            TenantContextMissing: when saving outside tenant context and
                outside a cross-tenant block.
            TenantMismatch: when the row's institution differs from the
                active context institution.
        """
        if not tenancy.is_cross_tenant():
            context_institution = tenancy.current_institution_id()
            if context_institution is None:
                raise tenancy.TenantContextMissing(
                    "Tenant-scoped save attempted without an active institution."
                )
            # New rows adopt the active institution; existing rows must match.
            if self.institution_id is None:
                self.institution_id = context_institution
            elif self.institution_id != context_institution:
                raise tenancy.TenantMismatch("Refusing to save a row owned by another institution.")
        super().save(*args, **kwargs)


class DepartmentScopedModel(TenantModel):
    """
    Abstract tenant model additionally scoped to one department.

    Attributes:
        department: protected FK to the department model named by the
            ``SPSEMS_DEPARTMENT_MODEL`` settings string, again with no reverse
            accessor.
    """

    department = models.ForeignKey(
        settings.SPSEMS_DEPARTMENT_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
    )
    # Explicit annotation for the same mypy/django-stubs resolution reason as
    # TenantModel.institution_id above.
    department_id: uuid.UUID | None

    class Meta:
        """Mark the model abstract; concrete apps subclass it."""

        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        """
        Persist the row after proving department/institution consistency.

        Purpose:
            A department-scoped row may only reference a department of its own
            institution; the check reads the department model through the app
            registry and ``_base_manager`` so this module never imports the
            institutions app (decisions-log row 10).

        Args:
            *args/**kwargs: forwarded to Django's ``Model.save``.

        Raises:
            ValueError: when the row carries no department reference.
            TenantMismatch: when the department belongs to a different
                institution than the row; plus every exception documented on
                ``TenantModel.save``.
        """
        if self.department_id is None:
            # Structural guard: department-scoped rows always name a department.
            raise ValueError("DepartmentScopedModel rows require a department.")

        # Resolve the department model by settings string, never by import.
        department_model = apps.get_model(settings.SPSEMS_DEPARTMENT_MODEL)
        # _base_manager bypasses default manager scoping deliberately: this is
        # a referential-integrity read, not tenant row access.
        department = department_model._base_manager.get(pk=self.department_id)
        if department.institution_id != self.institution_id:
            raise tenancy.TenantMismatch(
                "Refusing to save a department-scoped row whose department "
                "belongs to another institution."
            )
        super().save(*args, **kwargs)
