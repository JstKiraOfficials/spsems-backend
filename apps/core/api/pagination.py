"""
apps/core/api/pagination.py — Default cursor pagination for spsems-backend.

Cursor-based pagination is stable under concurrent inserts (unlike page-number
pagination which shifts page boundaries) and prevents O(n) OFFSET scans that
degrade at large offsets.

The default ordering ``("-created_at", "-id")`` is deterministic: ``created_at``
places newer records first (most common access pattern) while ``id`` (UUID)
breaks ties so the cursor is always unique.
"""

from rest_framework.pagination import CursorPagination


class DefaultCursorPagination(CursorPagination):
    """
    Project-wide default cursor pagination configuration.

    Attributes:
        page_size: default number of records per page (also ``PAGE_SIZE``
            in ``REST_FRAMEWORK`` settings for schema generation).
        page_size_query_param: query parameter name clients use to request a
            different page size.
        max_page_size: hard ceiling; clients may not exceed this.
        ordering: tuple of model fields defining a stable, unique ordering for
            the cursor encoder; must match indexed columns.
    """

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
    # Newest-first by creation time; UUID id breaks ties deterministically.
    ordering = ("-created_at", "-id")
