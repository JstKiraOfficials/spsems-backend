"""
apps/core/api/views.py — Tenant-activating base views for spsems-backend.

``CoreViewMixin`` activates the tenant context after DRF authentication so
every downstream view automatically operates within the authenticated user's
institution without manual context management.

``BaseAPIView``, ``BaseGenericAPIView``, and ``BaseGenericViewSet`` combine
the mixin with the standard DRF base classes and serve as the sole allowed
parent classes for domain views (decisions-log row 12).

Boundary:
    - Tenant activation reads ``request.user.institution_id``; it never
      queries the database itself.
    - Cross-tenant admin views must still use ``cross_tenant(reason=...)``
      explicitly; this mixin does not bypass the isolation rules.
"""

from typing import Any

from rest_framework.generics import GenericAPIView
from rest_framework.request import Request
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from apps.core import tenancy


class CoreViewMixin:
    """
    Mixin that activates the tenant context after DRF's ``initial`` phase.

    Purpose:
        Ensures the authenticated user's institution is active for the
        duration of the view call, so ``TenantModel.objects`` and
        ``TenantModel.save`` see the correct tenant without each view
        managing context manually.

    Activation logic:
        - Only activates when ``request.user`` is authenticated **and** has a
          non-None ``institution_id`` attribute.
        - Anonymous requests and platform-admin requests (no institution)
          leave the context empty; views that need cross-tenant access must
          open an explicit ``cross_tenant`` block.
    """

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        """
        Run DRF initialisation then activate the tenant context if applicable.

        Args:
            request: the incoming DRF request (user is populated after
                ``super().initial()`` completes authentication).
            *args: positional arguments forwarded to the view handler.
            **kwargs: keyword arguments forwarded to the view handler.

        Returns:
            None; raises ``PermissionDenied`` / ``NotAuthenticated`` via
            DRF's standard mechanism when permission checks fail.
        """
        # Authentication, permission, and throttle checks run here.
        super().initial(request, *args, **kwargs)  # type: ignore[misc]

        # Activate the tenant context when the authenticated user carries an
        # institution_id — allows TenantModel.objects and .save to work.
        institution_id = getattr(request.user, "institution_id", None)
        if request.user.is_authenticated and institution_id is not None:
            tenancy.activate(institution_id)


class BaseAPIView(CoreViewMixin, APIView):
    """
    Base class for simple API views with tenant activation.

    Use for views that do not need DRF's generic queryset/serializer
    machinery (e.g. authentication endpoints, health checks).
    """


class BaseGenericAPIView(CoreViewMixin, GenericAPIView):
    """
    Base class for generic API views with tenant activation.

    Use for views that work with a single model/serializer pair (e.g.
    retrieve, update, destroy).
    """


class BaseGenericViewSet(CoreViewMixin, GenericViewSet):
    """
    Base class for GenericViewSet-based views with tenant activation.

    Use for router-based viewsets that group CRUD actions on a resource.
    """
