"""
apps/core/tests/factories.py — Shared tenant-aware factory base.

Provides ``TenantDjangoModelFactory``: a factory base that creates
``TenantModel`` rows safely regardless of the ambient tenant context by
opening an explicitly audited ``cross_tenant`` block whenever no
institution context is active. Domain factories subclass this base so test
setup never trips ``TenantContextMissing``.

This module lives under core's tests package so every later app can reuse
it without importing a domain app from another domain app.
"""

from typing import Any

import factory
from factory.base import BaseFactory

from apps.core import tenancy


class TenantDjangoModelFactory(factory.django.DjangoModelFactory):
    """
    Base factory that honours tenant context during row creation.

    Behaviour:
        - When an institution context is active, creation proceeds normally
          (the model's save path assigns/validates that institution).
        - When no context is active — typical during fixture building —
          creation is wrapped in a ``cross_tenant`` block carrying the
          constant audited reason ``"test factory"`` so the bypass is always
          visible in logs.
    """

    class Meta:
        """Abstract factory metadata."""

        abstract = True

    @classmethod
    def _create(cls, model_class: type[Any], *args: Any, **kwargs: Any) -> Any:
        """
        Instantiate and persist a tenant model row under a safe bypass.

        Args:
            model_class: the Django model class being built.
            *args/**kwargs: forwarded constructor values (including the
                explicit ``institution`` kwarg supplied by factories).

        Returns:
            The persisted model instance.

        Raises:
            Propagates any creation error after the bypass is closed.
        """
        if tenancy.current_institution_id() is None:
            # No ambient tenant: open the audited bypass for row creation.
            with tenancy.cross_tenant("test factory"):
                return super()._create(model_class, *args, **kwargs)
        return super()._create(model_class, *args, **kwargs)


# Re-export for type checkers: BaseFactory generic root used by subclasses.
FactoryRoot = BaseFactory
