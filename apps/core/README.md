# apps/core/

## Purpose

Domain-agnostic core building blocks for `spsems-backend`: the contextvars-based tenant context (`core.tenancy`), the abstract model hierarchy (`core.models`: `BaseModel`, `TenantModel`, `DepartmentScopedModel`, `TenantManager`), and login identifier normalisation helpers (`core.identifiers`). This app owns no business domain of its own and must never import a domain application; tenant models are referenced only through the `SPSEMS_INSTITUTION_MODEL` and `SPSEMS_DEPARTMENT_MODEL` settings strings (decisions-log rows 10–13).

---

## Endpoints

None. The core app exposes no HTTP endpoints; base API views arrive in Phase 07.

---

## Related screens

None. Core behaviour surfaces indirectly through every authenticated screen served by later domain apps.

---

## Others

### Module inventory

| Module | Provides |
|---|---|
| `tenancy.py` | `activate` / `deactivate` / `current_institution_id` / `use_institution` / `cross_tenant` / `is_cross_tenant`, plus `TenantContextMissing` and `TenantMismatch` |
| `models.py` | Abstract `BaseModel` (UUID pk + audit timestamps), `TenantModel` with tenant-scoped manager and save guards, `DepartmentScopedModel` with department/institution consistency checks |
| `identifiers.py` | `normalise_identifier`, `build_username`, `build_platform_username` |
| `logging.py` | `RequestIDFilter`, `set_request_id`, `get_request_id`, `reset_request_id` |
| `middleware.py` | `RequestIDMiddleware` (first in MIDDLEWARE), `TenantContextMiddleware` (after AuthenticationMiddleware) |
| `views.py` | `handler404` and `handler500` returning the standard JSON error envelope |
| `api/` | `ConflictError`, `exception_handler`, `DenyAll`, `DefaultCursorPagination`, `BaseAPIView`, `BaseGenericAPIView`, `BaseGenericViewSet` |

### Invariants

- Tenant-scoped queries fail closed: without an active institution the manager raises `TenantContextMissing` instead of returning unfiltered rows.
- `cross_tenant(reason=...)` is the only sanctioned bypass; it requires a non-empty reason and logs a `cross_tenant_access` WARNING audit event naming the caller.
- `TenantModel.save` assigns the active institution to new rows and rejects cross-institution saves with `TenantMismatch`.
- All models are abstract, so this app produces no migrations.

### Settings consumed

`SPSEMS_INSTITUTION_MODEL`, `SPSEMS_DEPARTMENT_MODEL` (string references resolved at runtime via `apps.get_model`, never domain imports).
