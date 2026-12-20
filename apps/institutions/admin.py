"""
apps/institutions/admin.py — Django admin registrations for the tenant hierarchy.

Registers Institution, Faculty, and Department with search, filters, and
list columns tuned for operators. Tenant-scoped models are administered
cross-tenant by design: the Django admin is an internal operations tool
whose users are platform staff, so the models' scoped default managers are
bypassed here via explicit unscoped querysets.
"""

from typing import Any

from django.contrib import admin

from .models import Department, Faculty, Institution


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    """
    Admin configuration for the tenant root model.

    Attributes:
        list_display: identity, lifecycle, and labelling columns.
        list_filter: lifecycle status for quick segmentation.
        search_fields: name/slug/code lookup helpers.
        readonly_fields: immutable identity fields post-creation.
    """

    list_display = ("name", "slug", "code", "status", "faculty_label")
    list_filter = ("status",)
    search_fields = ("name", "slug", "code")
    # code/slug are immutable by model design; keep them visible but locked.
    readonly_fields = ("code", "slug")

    def get_readonly_fields(self, request: Any, obj: Any = None) -> tuple[str, ...] | Any:
        """
        Lock identity fields only for already-persisted rows.

        Args:
            request: the admin request.
            obj: the institution being edited, or None when adding.

        Returns:
            A tuple of field names rendered read-only.
        """
        if obj is None:
            return ()
        return super().get_readonly_fields(request, obj)


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    """
    Admin configuration for faculty rows (cross-tenant operator view).

    Attributes:
        list_display: tier identity plus tenant ownership.
        list_filter: default-faculty flag and institution.
        search_fields: name/code search within the selected institution.
    """

    list_display = ("name", "code", "institution", "is_default")
    list_filter = ("is_default", "institution")
    search_fields = ("name", "code")

    def get_queryset(self, request: Any) -> Any:
        """
        Return an unscoped queryset for operator administration.

        Args:
            request: the admin request.

        Returns:
            The base-manager queryset (no tenant filtering) because admin
            users operate across tenants by design.
        """
        return Faculty._base_manager.get_queryset()


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    """
    Admin configuration for department rows (cross-tenant operator view).

    Attributes:
        list_display: tier identity plus tenant and faculty ownership.
        list_filter: institution and faculty segmentation.
        search_fields: name/code search within filters.
    """

    list_display = ("name", "code", "institution", "faculty")
    list_filter = ("institution", "faculty")
    search_fields = ("name", "code")

    def get_queryset(self, request: Any) -> Any:
        """
        Return an unscoped queryset for operator administration.

        Args:
            request: the admin request.

        Returns:
            The base-manager queryset (no tenant filtering) because admin
            users operate across tenants by design.
        """
        return Department._base_manager.get_queryset()
