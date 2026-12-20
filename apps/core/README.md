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
| `views.py` | `healthz` (liveness, GET /healthz), `readyz` (readiness, GET /readyz, checks DB + Redis×2), `handler404`, `handler500` |
| `storage.py` | `PrivateStorage` (S3Boto3Storage, no ACL, querystring auth), `build_key`, `presigned_upload`, `presigned_download` |
| `api/` | `ConflictError`, `exception_handler`, `DenyAll`, `DefaultCursorPagination`, `BaseAPIView`, `BaseGenericAPIView`, `BaseGenericViewSet` |
| `tests/factories.py` | Shared tenant-aware `TenantDjangoModelFactory` base reused by every domain app's factories |

### Invariants

- Tenant-scoped queries fail closed: without an active institution the manager raises `TenantContextMissing` instead of returning unfiltered rows.
- `cross_tenant(reason=...)` is the only sanctioned bypass; it requires a non-empty reason and logs a `cross_tenant_access` WARNING audit event naming the caller.
- `TenantModel.save` assigns the active institution to new rows and rejects cross-institution saves with `TenantMismatch`.
- All models are abstract, so this app produces no migrations.

### Storage settings consumed

| Setting | Purpose |
|---|---|
| `STORAGE_ENDPOINT_URL` | S3-compatible endpoint (empty = AWS SDK default; set to `http://localhost:9000` for MinIO) |
| `STORAGE_ACCESS_KEY_ID` / `STORAGE_SECRET_ACCESS_KEY` | Bucket credentials (use MinIO admin creds locally; IAM role in production) |
| `STORAGE_PRIVATE_BUCKET` | Default bucket name (`spsems-private`) |
| `STORAGE_REGION` | AWS/MinIO region (`us-east-1`) |

All buckets are private (`default_acl=None`, `querystring_auth=True`). Never grant public-read ACL.
