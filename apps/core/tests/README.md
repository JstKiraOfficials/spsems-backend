# apps/core/tests/

## Purpose

Tests for the core app's tenant context, identifier normalisation, and module import health. These tests are intentionally database-free; concrete tenant model and manager behaviour is exercised from Phase 09 onward, once the institutions app provides real tenant rows.

---

## Endpoints

None. Tests only.

---

## Related screens

None.

---

## Others

### Test inventory

| Test module | What it covers |
|---|---|
| `test_tenancy.py` | Activation/clearing, nesting-safe `use_institution` restoration (including the exception path), mandatory cross-tenant reason with the `cross_tenant_access` WARNING audit event, and import-smoke coverage for `core.models`/`core.apps` |
| `test_identifiers.py` | Whitespace stripping/collapse, uppercasing, empty/overlong/control-character rejection, and composite username builders |
| `test_api_foundations.py` | Full error-code mapping, stack-trace suppression when DEBUG=False, request-ID middleware (accept/replace/reset), DenyAll permission, and tenant context activation via BaseAPIView |
| `test_health.py` | `/healthz` liveness and `/readyz` readiness probes (happy path + 503 on dependency failure) |
| `test_storage.py` | `build_key` invalid-part rejection and valid-key structure; presigned upload/download structure and content-disposition handling (moto mock_aws) |
| `factories.py` | Shared tenant-aware `TenantDjangoModelFactory` base: opens an audited `cross_tenant("test factory")` block whenever row creation happens without an active institution context |

The repository-root `conftest.py` autouse fixture clears tenant context after every test, so no test can leak institution or cross-tenant state.
