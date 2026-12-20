# apps/core/api/

## Purpose

Shared DRF building blocks for all `spsems-backend` API endpoints: the standard JSON error envelope with request-ID correlation, the `DenyAll` default permission class that makes the entire API closed by default, `DefaultCursorPagination`, and the `CoreViewMixin`-based view base classes that activate tenant context after authentication.

---

## Endpoints

None directly. This sub-package provides base classes and utilities consumed by all `/api/v1/` endpoints added in later phases. `BaseAPIView`, `BaseGenericAPIView`, and `BaseGenericViewSet` are the only allowed parent classes for domain views.

---

## Related screens

All Next.js web and Flutter mobile client screens that call API endpoints — the error envelope, pagination, and permission defaults in this package apply to every screen.

---

## Others

### Module inventory

| Module | Provides |
|---|---|
| `exceptions.py` | `ConflictError` (409), `exception_handler` mapping all error types to the standard `{"code","message","details","request_id"}` envelope |
| `permissions.py` | `DenyAll` — the default permission; every view must override it explicitly |
| `pagination.py` | `DefaultCursorPagination` — cursor-based, 20 per page, max 100, ordered by `(-created_at, -id)` |
| `views.py` | `CoreViewMixin`, `BaseAPIView`, `BaseGenericAPIView`, `BaseGenericViewSet` — tenant-activating base classes |

### Error code table

| Code | Status | Trigger |
|---|---|---|
| `validation_error` | 400 | `ValidationError` |
| `not_authenticated` | 401 | `NotAuthenticated` / `AuthenticationFailed` |
| `permission_denied` | 403 | `PermissionDenied` or the `DenyAll` default |
| `not_found` | 404 | `NotFound` / `Http404` |
| `method_not_allowed` | 405 | `MethodNotAllowed` |
| `conflict` | 409 | `ConflictError` |
| `rate_limited` | 429 | `Throttled` (with `Retry-After` header) |
| `server_error` | 500 | `TenantContextMissing`, `TenantMismatch`, unhandled exceptions |
